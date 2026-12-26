// Phase 7D multi-lane parallel RD 2D FFT engine (512-pt range IFFT + 256-pt Doppler FFT).
// Uses LANES parallel II=1 pipelined fft_vector cores sharing an independent full-duplex
// external frame-buffer interface, with registered broadcast input and 2-stage pipelined
// write output mux + round8/clip18 for >= 100 MHz timing closure on ECP5-85F.
module rd_frame_parallel #(
    parameter integer LANES = 6
)(
    input  wire               clk, rst, start,
    // Read request / response channel (in-order responses, arbitrary read latency & stalls).
    output wire               rd_req_valid,
    input  wire               rd_req_ready,
    output wire        [16:0] rd_req_addr,
    input  wire               rd_rsp_valid,
    input  wire signed [35:0] rd_rsp_re, rd_rsp_im,
    // Write request channel (full backpressure support).
    output wire               wr_req_valid,
    input  wire               wr_req_ready,
    output wire        [16:0] wr_req_addr,
    output wire signed [35:0] wr_req_re, wr_req_im,
    output reg                busy, done, overflow, saturation
);
    localparam [1:0] L_IDLE = 2'd0, L_LOAD = 2'd1, L_COMP = 2'd2, L_STORE = 2'd3;
    localparam [1:0] G_IDLE = 2'd0, G_RUN = 2'd1;
    localparam integer LANE_W = 3;

    (* fsm_encoding="none" *) reg [1:0] gstate;
    reg        axis;
    reg  [9:0] next_vec, done_vecs;
    wire [9:0] total_vecs   = axis ? 10'd512 : 10'd256;
    wire [8:0] last_sample  = axis ? 9'd255  : 9'd511;

    reg  [1:0] lane_state [0:LANES-1];
    reg  [8:0] lane_vec   [0:LANES-1];

    reg  [LANES-1:0] lane_start;
    wire [LANES-1:0] lane_in_ready;
    wire [LANES-1:0] lane_out_valid;
    wire [LANES-1:0] lane_out_ready;
    wire [LANES-1:0] lane_done;
    wire [LANES-1:0] lane_overflow;
    wire signed [35:0] lane_out_re  [0:LANES-1];
    wire signed [35:0] lane_out_im  [0:LANES-1];
    wire        [8:0]  lane_out_idx [0:LANES-1];

    // Registered broadcast input stage (isolates external rd_rsp pins from 6-lane EBR inputs).
    reg  [LANES-1:0]   feed_v_r;
    reg  signed [35:0] feed_re_r, feed_im_r;

    // Read channel controller.
    reg               rd_active;
    reg  [LANE_W-1:0] rd_lane;
    reg  [8:0]        rd_vec;
    reg  [8:0]        rd_issue_idx, rd_recv_idx;
    reg               rd_issue_done;

    // 2-stage pipelined Write channel controller:
    //   Stage 1 (mux_v): registers 6-to-1 lane output mux + target address.
    //   Stage 2 (wr_buf_v): performs round8 + clip18 + saturation from registered Stage 1 FFs.
    reg               wr_active;
    reg  [LANE_W-1:0] wr_lane;
    reg  [8:0]        wr_vec;

    reg               mux_v;
    reg               mux_axis;
    reg        [16:0] mux_addr;
    reg signed [35:0] mux_re, mux_im;

    reg               wr_buf_valid;
    reg        [16:0] wr_buf_addr;
    reg signed [35:0] wr_buf_re, wr_buf_im;

    function automatic signed [35:0] round8(input signed [35:0] x);
        reg signed [35:0] q;
        begin
            q = x >>> 8;
            round8 = q + (((x[7:0] > 8'h80) || ((x[7:0] == 8'h80) && q[0])) ? 36'sd1 : 36'sd0);
        end
    endfunction

    function automatic signed [35:0] clip18(input signed [35:0] x);
        clip18 = (x > 36'sd131071) ? 36'sd131071 : ((x < -36'sd131072) ? -36'sd131072 : x);
    endfunction

    // Flow control between Stage 1 (mux_v) and Stage 2 (wr_buf_valid):
    // Stage 2 can accept whenever (!wr_buf_valid || wr_req_ready).
    // Stage 1 can accept whenever (!mux_v || stage2_ready) — break wr_req_ready combo fanout to lanes
    // by gating lane_out_ready only on !mux_v when wr_buf_valid is full? Better: keep 2-deep skid
    // where stage1_can_accept = !mux_v || !wr_buf_valid (100% FF-driven, zero path from wr_req_ready to lanes!).
    wire stage2_adv = !wr_buf_valid || wr_req_ready;
    wire stage1_rdy = !mux_v || stage2_adv;

    genvar g;
    generate
        for (g = 0; g < LANES; g = g + 1) begin : gen_lane
            assign lane_out_ready[g] = wr_active && (wr_lane == g[LANE_W-1:0]) && stage1_rdy;
            fft_vector u_fft(
                .clk(clk), .rst(rst), .start(lane_start[g]),
                .size512(!axis), .inverse(!axis), .unitary(1'b1),
                .in_valid(feed_v_r[g]), .in_re(feed_re_r), .in_im(feed_im_r),
                .in_ready(lane_in_ready[g]),
                .out_valid(lane_out_valid[g]), .out_ready(lane_out_ready[g]),
                .out_re(lane_out_re[g]), .out_im(lane_out_im[g]),
                .out_index(lane_out_idx[g]),
                .done(lane_done[g]), .overflow(lane_overflow[g])
            );
        end
    endgenerate

    reg               has_idle_lane, has_out_lane;
    reg  [LANE_W-1:0] pick_idle_lane, pick_out_lane;
    integer k;
    always @(*) begin
        has_idle_lane  = 1'b0;
        pick_idle_lane = {LANE_W{1'b0}};
        has_out_lane   = 1'b0;
        pick_out_lane  = {LANE_W{1'b0}};
        for (k = LANES - 1; k >= 0; k = k - 1) begin
            if (lane_state[k] == L_IDLE) begin
                has_idle_lane  = 1'b1;
                pick_idle_lane = k[LANE_W-1:0];
            end
            if (lane_state[k] == L_COMP && lane_out_valid[k]) begin
                has_out_lane  = 1'b1;
                pick_out_lane = k[LANE_W-1:0];
            end
        end
    end

    wire               sel_out_valid = lane_out_valid[wr_lane];
    wire signed [35:0] sel_out_re    = lane_out_re[wr_lane];
    wire signed [35:0] sel_out_im    = lane_out_im[wr_lane];
    wire        [8:0]  sel_out_idx   = lane_out_idx[wr_lane];
    wire        [7:0]  sel_shifted   = sel_out_idx[7:0] ^ 8'h80;
    wire        [16:0] sel_wr_addr   = axis ? {wr_vec, sel_shifted} : {sel_out_idx, wr_vec[7:0]};
    wire               mux_take      = wr_active && sel_out_valid && stage1_rdy;

    // Stage 2 combinational round8 + clip18 from registered mux_re/mux_im FFs.
    wire signed [35:0] s2_round_re = round8(mux_re);
    wire signed [35:0] s2_round_im = round8(mux_im);
    wire signed [35:0] s2_clip_re  = clip18(s2_round_re);
    wire signed [35:0] s2_clip_im  = clip18(s2_round_im);

    assign rd_req_valid = rd_active && !rd_issue_done;
    assign rd_req_addr  = axis ? {rd_vec, rd_issue_idx[7:0]} : {rd_issue_idx, rd_vec[7:0]};

    assign wr_req_valid = wr_buf_valid;
    assign wr_req_addr  = wr_buf_addr;
    assign wr_req_re    = wr_buf_re;
    assign wr_req_im    = wr_buf_im;

    always @(posedge clk) begin
        if (rst) begin
            gstate <= G_IDLE;
            axis <= 1'b0;
            busy <= 1'b0;
            done <= 1'b0;
            overflow <= 1'b0;
            saturation <= 1'b0;
            next_vec <= 10'd0;
            done_vecs <= 10'd0;
            rd_active <= 1'b0;
            rd_issue_done <= 1'b0;
            wr_active <= 1'b0;
            mux_v <= 1'b0;
            wr_buf_valid <= 1'b0;
            lane_start <= {LANES{1'b0}};
            feed_v_r <= {LANES{1'b0}};
            for (k = 0; k < LANES; k = k + 1) begin
                lane_state[k] <= L_IDLE;
                lane_vec[k]   <= 9'd0;
            end
        end else begin
            done <= 1'b0;
            lane_start <= {LANES{1'b0}};

            // Registered broadcast input into loading lane.
            feed_v_r <= {LANES{1'b0}};
            if (rd_active && rd_rsp_valid) begin
                feed_v_r[rd_lane] <= 1'b1;
                feed_re_r <= axis ? rd_rsp_re : (rd_rsp_re <<< 3);
                feed_im_r <= axis ? rd_rsp_im : (rd_rsp_im <<< 3);
            end

            // Stage 2: advance mux_v -> wr_buf_valid when Stage 2 can accept.
            if (stage2_adv) begin
                if (mux_v) begin
                    wr_buf_valid <= 1'b1;
                    wr_buf_addr  <= mux_addr;
                    wr_buf_re    <= mux_axis ? s2_clip_re : mux_re;
                    wr_buf_im    <= mux_axis ? s2_clip_im : mux_im;
                    if (mux_axis && (s2_round_re != s2_clip_re || s2_round_im != s2_clip_im))
                        saturation <= 1'b1;
                    mux_v <= 1'b0;
                end else begin
                    wr_buf_valid <= 1'b0;
                end
            end

            // Stage 1: accept from selected write lane (note: if mux_v was just consumed above,
            // stage1_rdy was !mux_v || !wr_buf_valid, so mux_take never overwrites an unconsumed mux_v).
            if (mux_take) begin
                mux_v    <= 1'b1;
                mux_axis <= axis;
                mux_addr <= sel_wr_addr;
                mux_re   <= sel_out_re;
                mux_im   <= sel_out_im;
                if (sel_out_idx == last_sample) begin
                    wr_active <= 1'b0;
                end
            end

            // Track lane completions.
            for (k = 0; k < LANES; k = k + 1) begin
                if (lane_done[k]) begin
                    if (lane_overflow[k]) overflow <= 1'b1;
                    lane_state[k] <= L_IDLE;
                    done_vecs <= done_vecs + 10'd1;
                end
            end

            case (gstate)
            G_IDLE: begin
                if (start) begin
                    gstate <= G_RUN;
                    axis <= 1'b0;
                    next_vec <= 10'd0;
                    done_vecs <= 10'd0;
                    busy <= 1'b1;
                    overflow <= 1'b0;
                    saturation <= 1'b0;
                    rd_active <= 1'b0;
                    wr_active <= 1'b0;
                end
            end

            G_RUN: begin
                if (!rd_active) begin
                    if (next_vec < total_vecs && has_idle_lane) begin
                        rd_active <= 1'b1;
                        rd_lane <= pick_idle_lane;
                        rd_vec <= next_vec[8:0];
                        rd_issue_idx <= 9'd0;
                        rd_recv_idx <= 9'd0;
                        rd_issue_done <= 1'b0;
                        lane_start[pick_idle_lane] <= 1'b1;
                        lane_state[pick_idle_lane] <= L_LOAD;
                        lane_vec[pick_idle_lane] <= next_vec[8:0];
                        next_vec <= next_vec + 10'd1;
                    end
                end else begin
                    if (!rd_issue_done && rd_req_ready) begin
                        if (rd_issue_idx == last_sample) rd_issue_done <= 1'b1;
                        else rd_issue_idx <= rd_issue_idx + 9'd1;
                    end
                    if (rd_rsp_valid) begin
                        if (rd_recv_idx == last_sample) begin
                            rd_active <= 1'b0;
                            lane_state[rd_lane] <= L_COMP;
                        end else begin
                            rd_recv_idx <= rd_recv_idx + 9'd1;
                        end
                    end
                end

                if (!wr_active && has_out_lane) begin
                    wr_active <= 1'b1;
                    wr_lane <= pick_out_lane;
                    wr_vec <= lane_vec[pick_out_lane];
                    lane_state[pick_out_lane] <= L_STORE;
                end

                if (done_vecs == total_vecs && !wr_buf_valid && !mux_v && !wr_active) begin
                    if (axis) begin
                        gstate <= G_IDLE;
                        busy <= 1'b0;
                        done <= 1'b1;
                    end else begin
                        axis <= 1'b1;
                        next_vec <= 10'd0;
                        done_vecs <= 10'd0;
                    end
                end
            end
            default: gstate <= G_IDLE;
            endcase
        end
    end
endmodule
