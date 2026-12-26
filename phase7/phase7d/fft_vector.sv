// Phase 7D pipelined II=1 radix-2 DIT integer FFT (Q26 twiddle, round-to-nearest-even).
// Uses ping-pong dual-bank vector EBRs and 3-stage pipelined 36x28 DSP multipliers.
// Supports 512/256-pt unitary RD IFFT/FFT (F19) and 256-pt unscaled history FFT (F24).
module fft_vector(
    input  wire               clk, rst, start, size512, inverse, unitary,
    input  wire               in_valid,
    input  wire signed [35:0] in_re, in_im,
    output wire               in_ready,
    output wire               out_valid,
    input  wire               out_ready,
    output wire signed [35:0] out_re, out_im,
    output wire        [8:0]  out_index,
    output reg                done, overflow
);
    localparam [1:0] S_IDLE = 2'd0, S_LOAD = 2'd1, S_RUN = 2'd2, S_OUT = 2'd3;
    (* fsm_encoding="none" *) reg [1:0] state;

    reg        n512, inv, norm;
    reg        bank_sel; // Source bank during S_RUN and S_OUT; destination is ~bank_sel.
    reg        issue_active;
    reg  [8:0] load_index, base, j, half_len, stride, tw_idx;
    reg  [3:0] stage;

    wire [8:0] last_index = n512 ? 9'd511 : 9'd255;
    wire [8:0] u_addr     = base + j;
    wire [8:0] v_addr     = u_addr + half_len;
    wire       stage_scale = norm && !stage[0];
    wire       do_out_scale = norm && n512;

    // Two ping-pong true-dual-port EBR banks (each 512 x 36 re + 512 x 36 im).
    reg signed [35:0] mem0_re [0:511];
    reg signed [35:0] mem0_im [0:511];
    reg signed [35:0] mem1_re [0:511];
    reg signed [35:0] mem1_im [0:511];

    // Q26 twiddle table (256 entries of {wr[27:0], wi[27:0]}).
    reg [55:0] twiddle [0:255];
    initial $readmemh("twiddle_q26.hex", twiddle);

    function automatic [8:0] reverse_index(input [8:0] x, input full);
        integer k;
        reg [8:0] y;
        begin
            for (k = 0; k < 9; k = k + 1) y[k] = x[8-k];
            reverse_index = full ? y : (y >> 1);
        end
    endfunction

    function automatic signed [36:0] round26_37(input signed [64:0] x);
        reg signed [64:0] q;
        reg signed [64:0] res;
        begin
            q = x >>> 26;
            res = q + ((x[25:0] > 26'h2000000) || ((x[25:0] == 26'h2000000) && q[0]));
            round26_37 = res[36:0];
        end
    endfunction

    function automatic signed [36:0] round1(input signed [36:0] x);
        reg signed [36:0] q;
        begin
            q = x >>> 1;
            round1 = q + ((x[0] && x[1]) ? 37'sd1 : 37'sd0);
        end
    endfunction

    function automatic exceeds36(input signed [36:0] x);
        exceeds36 = (x[36] != x[35]);
    endfunction

    // Output streaming state & 16-entry circular buffer for stall-free pipelined drain.
    reg  [8:0] out_rd_idx, out_sent_idx;
    reg        out_rd_done;
    reg signed [35:0] fifo_re [0:15];
    reg signed [35:0] fifo_im [0:15];
    reg  [3:0] fifo_wr_ptr, fifo_rd_ptr;
    reg  [4:0] fifo_count;

    wire out_issue_ok = (state == S_OUT) && !out_rd_done && (fifo_count < 5'd8);

    // Pipeline control shift registers:
    // Butterfly path (S_RUN):
    //   s0 (issue addr) -> s1 (EBR out) -> s2 (FF reg & mul in) -> s3 -> s4 -> s5 (mul out)
    //   -> s6 (pr/pi) -> s7 (round26) -> s8 (add/sub + round1 + EBR write)
    // Output path (S_OUT):
    //   unscaled: s0 -> s1 (EBR out) -> s2 (push FIFO)
    //   scaled:   s0 -> s1 (EBR out) -> s2 (FF reg & mul in) -> s3 -> s4 -> s5 (mul out)
    //             -> s6 (round26 + push FIFO)
    reg        bf_v1, bf_v2, bf_v3, bf_v4, bf_v5, bf_v6, bf_v7, bf_v8;
    reg        sc_v1, sc_v2, sc_v3, sc_v4, sc_v5, sc_v6;
    reg        un_v1, un_v2;

    reg  [8:0] u_p1, u_p2, u_p3, u_p4, u_p5, u_p6, u_p7, u_p8;
    reg  [8:0] v_p1, v_p2, v_p3, v_p4, v_p5, v_p6, v_p7, v_p8;
    reg        scale_p1, scale_p2, scale_p3, scale_p4, scale_p5, scale_p6, scale_p7, scale_p8;

    wire bf_pipe_busy = bf_v1 | bf_v2 | bf_v3 | bf_v4 | bf_v5 | bf_v6 | bf_v7 | bf_v8;

    // EBR read outputs (registered inside EBRs at posedge of s0 -> valid in s1).
    reg signed [35:0] b0_ur, b0_ui, b0_vr, b0_vi;
    reg signed [35:0] b1_ur, b1_ui, b1_vr, b1_vi;
    reg        [55:0] tw_s1;

    // Stage 8 writeback values (computed combinationally from registered s8_ar..bi).
    reg signed [36:0] s8_ar, s8_ai, s8_br, s8_bi;
    wire signed [36:0] wb_au = scale_p8 ? round1(s8_ar) : s8_ar;
    wire signed [36:0] wb_av = scale_p8 ? round1(s8_ai) : s8_ai;
    wire signed [36:0] wb_bu = scale_p8 ? round1(s8_br) : s8_br;
    wire signed [36:0] wb_bv = scale_p8 ? round1(s8_bi) : s8_bi;

    wire load_fire = (state == S_LOAD) && in_valid;
    wire run_issue = (state == S_RUN) && issue_active;

    // Bank 0 port A & B control.
    wire       b0_we_a   = load_fire || (bf_v8 && bank_sel);
    wire       b0_re_a   = (run_issue && !bank_sel) || (out_issue_ok && !bank_sel);
    wire [8:0] b0_addr_a = load_fire ? reverse_index(load_index, n512)
                         : (bf_v8 && bank_sel) ? u_p8
                         : (state == S_OUT) ? out_rd_idx : u_addr;
    wire signed [35:0] b0_din_ar = load_fire ? in_re : wb_au[35:0];
    wire signed [35:0] b0_din_ai = load_fire ? in_im : wb_av[35:0];

    wire       b0_we_b   = bf_v8 && bank_sel;
    wire       b0_re_b   = run_issue && !bank_sel;
    wire [8:0] b0_addr_b = b0_we_b ? v_p8 : v_addr;

    // Bank 1 port A & B control.
    wire       b1_we_a   = bf_v8 && !bank_sel;
    wire       b1_re_a   = (run_issue && bank_sel) || (out_issue_ok && bank_sel);
    wire [8:0] b1_addr_a = b1_we_a ? u_p8
                         : (state == S_OUT) ? out_rd_idx : u_addr;

    wire       b1_we_b   = bf_v8 && !bank_sel;
    wire       b1_re_b   = run_issue && bank_sel;
    wire [8:0] b1_addr_b = b1_we_b ? v_p8 : v_addr;

    always @(posedge clk) begin
        if (b0_we_a) begin
            mem0_re[b0_addr_a] <= b0_din_ar;
            mem0_im[b0_addr_a] <= b0_din_ai;
        end else if (b0_re_a) begin
            b0_ur <= mem0_re[b0_addr_a];
            b0_ui <= mem0_im[b0_addr_a];
        end
    end
    always @(posedge clk) begin
        if (b0_we_b) begin
            mem0_re[b0_addr_b] <= wb_bu[35:0];
            mem0_im[b0_addr_b] <= wb_bv[35:0];
        end else if (b0_re_b) begin
            b0_vr <= mem0_re[b0_addr_b];
            b0_vi <= mem0_im[b0_addr_b];
        end
    end

    always @(posedge clk) begin
        if (b1_we_a) begin
            mem1_re[b1_addr_a] <= wb_au[35:0];
            mem1_im[b1_addr_a] <= wb_av[35:0];
        end else if (b1_re_a) begin
            b1_ur <= mem1_re[b1_addr_a];
            b1_ui <= mem1_im[b1_addr_a];
        end
    end
    always @(posedge clk) begin
        if (b1_we_b) begin
            mem1_re[b1_addr_b] <= wb_bu[35:0];
            mem1_im[b1_addr_b] <= wb_bv[35:0];
        end else if (b1_re_b) begin
            b1_vr <= mem1_re[b1_addr_b];
            b1_vi <= mem1_im[b1_addr_b];
        end
    end

    always @(posedge clk) begin
        if (run_issue) tw_s1 <= twiddle[tw_idx[7:0]];
    end

    // Stage 1 -> Stage 2: fabric FF isolation from EBR output (eliminates EBR->DSP critical path).
    wire signed [35:0] mux_ur = bank_sel ? b1_ur : b0_ur;
    wire signed [35:0] mux_ui = bank_sel ? b1_ui : b0_ui;
    wire signed [35:0] mux_vr = bank_sel ? b1_vr : b0_vr;
    wire signed [35:0] mux_vi = bank_sel ? b1_vi : b0_vi;

    reg signed [35:0] s2_ur, s2_ui, s2_mr, s2_mi;
    reg signed [27:0] s2_wr, s2_wi;

    // 4 pipelined 36x28 multipliers (16 MULT18X18D total).
    // In S_OUT with norm && n512, m0 and m3 compute ur * (1/sqrt(2)) and ui * (1/sqrt(2)).
    wire signed [63:0] m0_p, m1_p, m2_p, m3_p;
    mul36x28_pipe u_mul0(.clk(clk), .a(s2_mr), .b(s2_wr), .p(m0_p));
    mul36x28_pipe u_mul1(.clk(clk), .a(s2_mi), .b(s2_wi), .p(m1_p));
    mul36x28_pipe u_mul2(.clk(clk), .a(s2_mr), .b(s2_wi), .p(m2_p));
    mul36x28_pipe u_mul3(.clk(clk), .a(s2_mi), .b(s2_wr), .p(m3_p));

    // Delay ur, ui in parallel with the 3-cycle multiplier + 2-cycle pr/round26.
    reg signed [35:0] s3_ur, s3_ui, s4_ur, s4_ui, s5_ur, s5_ui, s6_ur, s6_ui, s7_ur, s7_ui;
    reg signed [64:0] s6_pr, s6_pi;
    reg signed [36:0] s7_tr, s7_ti;

    // Output scaling round26 (from m0_p, m3_p at s5 -> registered into FIFO at s6).
    reg signed [36:0] sc_r6, sc_i6;

    // Output FIFO push/pop with registered FWFT output stage (breaks FIFO->downstream timing path).
    wire fifo_push = un_v2 || sc_v6;
    wire signed [35:0] fifo_din_re = un_v2 ? s2_ur : sc_r6[35:0];
    wire signed [35:0] fifo_din_im = un_v2 ? s2_ui : sc_i6[35:0];

    reg out_valid_r;
    reg signed [35:0] out_re_r, out_im_r;
    wire out_fire = out_valid_r && out_ready;
    wire fifo_pop = (state == S_OUT) && (fifo_count != 5'd0) && (!out_valid_r || out_ready);

    assign in_ready  = (state == S_LOAD);
    assign out_valid = out_valid_r;
    assign out_re    = out_re_r;
    assign out_im    = out_im_r;
    assign out_index = out_sent_idx;

    always @(posedge clk) begin
        if (rst) begin
            state <= S_IDLE;
            done <= 1'b0;
            overflow <= 1'b0;
            issue_active <= 1'b0;
            bank_sel <= 1'b0;
            bf_v1 <= 1'b0; bf_v2 <= 1'b0; bf_v3 <= 1'b0; bf_v4 <= 1'b0;
            bf_v5 <= 1'b0; bf_v6 <= 1'b0; bf_v7 <= 1'b0; bf_v8 <= 1'b0;
            sc_v1 <= 1'b0; sc_v2 <= 1'b0; sc_v3 <= 1'b0; sc_v4 <= 1'b0; sc_v5 <= 1'b0; sc_v6 <= 1'b0;
            un_v1 <= 1'b0; un_v2 <= 1'b0;
            fifo_wr_ptr <= 4'd0;
            fifo_rd_ptr <= 4'd0;
            fifo_count <= 5'd0;
            out_valid_r <= 1'b0;
            out_re_r <= 36'sd0;
            out_im_r <= 36'sd0;
            out_rd_done <= 1'b0;
        end else begin
            done <= 1'b0;

            // Advance pipeline valid flags.
            bf_v1 <= run_issue;
            bf_v2 <= bf_v1;
            bf_v3 <= bf_v2;
            bf_v4 <= bf_v3;
            bf_v5 <= bf_v4;
            bf_v6 <= bf_v5;
            bf_v7 <= bf_v6;
            bf_v8 <= bf_v7;

            sc_v1 <= out_issue_ok && do_out_scale;
            sc_v2 <= sc_v1;
            sc_v3 <= sc_v2;
            sc_v4 <= sc_v3;
            sc_v5 <= sc_v4;
            sc_v6 <= sc_v5;

            un_v1 <= out_issue_ok && !do_out_scale;
            un_v2 <= un_v1;

            // Advance butterfly metadata.
            u_p1 <= u_addr; v_p1 <= v_addr; scale_p1 <= stage_scale;
            u_p2 <= u_p1;   v_p2 <= v_p1;   scale_p2 <= scale_p1;
            u_p3 <= u_p2;   v_p3 <= v_p2;   scale_p3 <= scale_p2;
            u_p4 <= u_p3;   v_p4 <= v_p3;   scale_p4 <= scale_p3;
            u_p5 <= u_p4;   v_p5 <= v_p4;   scale_p5 <= scale_p4;
            u_p6 <= u_p5;   v_p6 <= v_p5;   scale_p6 <= scale_p5;
            u_p7 <= u_p6;   v_p7 <= v_p6;   scale_p7 <= scale_p6;
            u_p8 <= u_p7;   v_p8 <= v_p7;   scale_p8 <= scale_p7;

            // Stage 1 -> Stage 2: capture EBR outputs into FFs.
            s2_ur <= mux_ur;
            s2_ui <= mux_ui;
            if (sc_v1) begin
                s2_mr <= mux_ur;
                s2_mi <= mux_ui;
                s2_wr <= 28'sd47453133;
                s2_wi <= 28'sd0;
            end else begin
                s2_mr <= mux_vr;
                s2_mi <= mux_vi;
                s2_wr <= $signed(tw_s1[55:28]);
                s2_wi <= inv ? -$signed(tw_s1[27:0]) : $signed(tw_s1[27:0]);
            end

            // Delay u alongside mul36x28_pipe (s2 -> s3 -> s4 -> s5 -> s6 -> s7).
            s3_ur <= s2_ur; s3_ui <= s2_ui;
            s4_ur <= s3_ur; s4_ui <= s3_ui;
            s5_ur <= s4_ur; s5_ui <= s4_ui;
            s6_ur <= s5_ur; s6_ui <= s5_ui;
            s7_ur <= s6_ur; s7_ui <= s6_ui;

            // Stage 5 -> Stage 6: complex product sum/diff, or output scaling round26.
            s6_pr <= $signed({m0_p[63], m0_p}) - $signed({m1_p[63], m1_p});
            s6_pi <= $signed({m2_p[63], m2_p}) + $signed({m3_p[63], m3_p});
            if (sc_v5) begin
                sc_r6 <= round26_37({m0_p[63], m0_p});
                sc_i6 <= round26_37({m3_p[63], m3_p});
            end

            // Stage 6 -> Stage 7: butterfly round26.
            s7_tr <= round26_37(s6_pr);
            s7_ti <= round26_37(s6_pi);

            // Stage 7 -> Stage 8: butterfly add/sub.
            s8_ar <= $signed({s7_ur[35], s7_ur}) + s7_tr;
            s8_ai <= $signed({s7_ui[35], s7_ui}) + s7_ti;
            s8_br <= $signed({s7_ur[35], s7_ur}) - s7_tr;
            s8_bi <= $signed({s7_ui[35], s7_ui}) - s7_ti;

            // Stage 8: overflow check (matches Phase 7C unscaled butterfly peak audit).
            if (bf_v8) begin
                if (exceeds36(s8_ar) || exceeds36(s8_ai) || exceeds36(s8_br) || exceeds36(s8_bi))
                    overflow <= 1'b1;
            end
            if (sc_v6) begin
                if (exceeds36(sc_r6) || exceeds36(sc_i6))
                    overflow <= 1'b1;
            end

            // Output FIFO and FWFT output register management.
            if (fifo_push) begin
                fifo_re[fifo_wr_ptr] <= fifo_din_re;
                fifo_im[fifo_wr_ptr] <= fifo_din_im;
                fifo_wr_ptr <= fifo_wr_ptr + 4'd1;
            end
            if (fifo_pop) begin
                out_re_r <= fifo_re[fifo_rd_ptr];
                out_im_r <= fifo_im[fifo_rd_ptr];
                out_valid_r <= 1'b1;
                fifo_rd_ptr <= fifo_rd_ptr + 4'd1;
            end else if (out_fire) begin
                out_valid_r <= 1'b0;
            end
            case ({fifo_push, fifo_pop})
                2'b10: fifo_count <= fifo_count + 5'd1;
                2'b01: fifo_count <= fifo_count - 5'd1;
                default: ;
            endcase

            // Main FSM.
            case (state)
            S_IDLE: begin
                if (start) begin
                    n512 <= size512;
                    inv  <= inverse;
                    norm <= unitary;
                    load_index <= 9'd0;
                    bank_sel <= 1'b0;
                    overflow <= 1'b0;
                    fifo_wr_ptr <= 4'd0;
                    fifo_rd_ptr <= 4'd0;
                    fifo_count <= 5'd0;
                    out_valid_r <= 1'b0;
                    state <= S_LOAD;
                end
            end

            S_LOAD: begin
                if (in_valid) begin
                    if (load_index == last_index) begin
                        base <= 9'd0;
                        j <= 9'd0;
                        tw_idx <= 9'd0;
                        half_len <= 9'd1;
                        stride <= 9'd256;
                        stage <= 4'd1;
                        bank_sel <= 1'b0;
                        issue_active <= 1'b1;
                        state <= S_RUN;
                    end else begin
                        load_index <= load_index + 9'd1;
                    end
                end
            end

            S_RUN: begin
                if (issue_active) begin
                    if (j == half_len - 9'd1) begin
                        j <= 9'd0;
                        tw_idx <= 9'd0;
                        if ({1'b0, base} + ({1'b0, half_len} << 1) > {1'b0, last_index}) begin
                            base <= 9'd0;
                            issue_active <= 1'b0;
                        end else begin
                            base <= base + (half_len << 1);
                        end
                    end else begin
                        j <= j + 9'd1;
                        tw_idx <= tw_idx + stride;
                    end
                end else if (!bf_pipe_busy) begin
                    bank_sel <= ~bank_sel;
                    if ((n512 && stage == 4'd9) || (!n512 && stage == 4'd8)) begin
                        out_rd_idx <= 9'd0;
                        out_sent_idx <= 9'd0;
                        out_rd_done <= 1'b0;
                        state <= S_OUT;
                    end else begin
                        stage <= stage + 4'd1;
                        half_len <= half_len << 1;
                        stride <= stride >> 1;
                        base <= 9'd0;
                        j <= 9'd0;
                        tw_idx <= 9'd0;
                        issue_active <= 1'b1;
                    end
                end
            end

            S_OUT: begin
                if (out_issue_ok) begin
                    if (out_rd_idx == last_index) out_rd_done <= 1'b1;
                    else out_rd_idx <= out_rd_idx + 9'd1;
                end
                if (out_fire) begin
                    if (out_sent_idx == last_index) begin
                        done <= 1'b1;
                        out_valid_r <= 1'b0;
                        state <= S_IDLE;
                    end else begin
                        out_sent_idx <= out_sent_idx + 9'd1;
                    end
                end
            end
            endcase
        end
    end
endmodule
