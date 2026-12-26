// Phase 7D integrated ASYM_F99 adaptive processing top-level (fits ECP5-85F CABGA381 I/O).
// Connects:
//   1. path_registration (causal 3-path coordinate search on previous-frame profile EMA)
//   2. history_ema_gate  (24-cell 256-pt history FFT, coherence, prediction, F99 gate & EMAs)
//   3. gain_scorer       (near-zero-Doppler background gain reciprocal + II=1 cell scorer)
//   4. ca_cfar_2d        (streaming 11x11 96-cell 2D CA-CFAR + 5x5 local max + Top-2 peaks)
module asym_f99_top(
    input  wire               clk, rst, seq_reset,
    // Control: load 24 reference cells (F11 signed 16-bit), then pulse frame_start.
    input  wire               ref_wr_en,
    input  wire        [4:0]  ref_wr_idx,
    input  wire signed [15:0] ref_wr_re, ref_wr_im,
    input  wire               frame_start,
    input  wire        [6:0]  frame_idx,
    output wire               reg_done,
    output wire        [6:0]  reg_h0, reg_h1, reg_h2,
    output wire               hist_done,
    output wire               hist_sat,
    // Near-gain reciprocal port (excess[3][11] stored on-chip; host supplies residual & 3 kernels).
    input  wire               ng_start,
    input  wire        [3:0]  ng_d_idx, // 0..10 (near Doppler offset 123..133)
    input  wire        [23:0] ng_residual,
    input  wire        [20:0] ng_k0, ng_k1, ng_k2,
    output wire               ng_busy, ng_done, ng_sat,
    output wire        [20:0] ng_gain,
    // Streaming 512x256 RD scoring + CA-CFAR path.
    input  wire               cfar_frame_start,
    input  wire               rd_valid,
    input  wire        [8:0]  rd_row,
    input  wire        [7:0]  rd_col,
    input  wire signed [17:0] rd_re, rd_im,
    input  wire        [20:0] rd_gain,
    output wire               cfar_valid,
    output wire        [8:0]  cfar_row,
    output wire        [7:0]  cfar_col,
    output wire               cfar_flag,
    output wire               cfar_is_max,
    output wire               top0_valid, top1_valid,
    // Compact readback mux for masks & Top-2 peak coordinates/scores.
    //   0: {12'd0, gate_open_mask}   1: {12'd0, applied_mask}
    //   2: {1'b0, top0_score}        3: {1'b0, top1_score}
    //   4: {19'd0, top0_row, top0_col}  5: {19'd0, top1_row, top1_col}
    input  wire        [2:0]  stat_sel,
    output reg         [35:0] stat_data
);
    // On-chip excess power ROM (3 paths x 11 near Doppler bins = 33 words of unsigned 24-bit F18).
    reg [23:0] excess_rom [0:63];
    initial $readmemh("excess_q18.hex", excess_rom);

    wire [23:0] ng_e0 = excess_rom[{2'd0, ng_d_idx}];
    wire [23:0] ng_e1 = excess_rom[{2'd1, ng_d_idx}];
    wire [23:0] ng_e2 = excess_rom[{2'd2, ng_d_idx}];

    wire        [4:0]  prof_addr;
    wire signed [19:0] prof_data;
    wire               reg_busy, hist_busy;
    wire        [23:0] gate_open_mask, applied_mask;
    wire        [8:0]  top0_row, top1_row;
    wire        [7:0]  top0_col, top1_col;
    wire        [34:0] top0_score, top1_score;

    reg [6:0] latched_frame_idx;
    always @(posedge clk) begin
        if (frame_start) latched_frame_idx <= frame_idx;
    end

    path_registration u_reg(
        .clk(clk), .rst(rst), .seq_reset(seq_reset),
        .start(frame_start), .frame_zero(frame_idx == 7'd0),
        .prof_addr(prof_addr), .prof_data(prof_data),
        .busy(reg_busy), .done(reg_done),
        .h0(reg_h0), .h1(reg_h1), .h2(reg_h2)
    );

    history_ema_gate u_hist(
        .clk(clk), .rst(rst), .seq_reset(seq_reset),
        .cell_wr_en(ref_wr_en), .cell_wr_idx(ref_wr_idx),
        .cell_wr_re(ref_wr_re), .cell_wr_im(ref_wr_im),
        .frame_start(reg_done), .frame_idx(latched_frame_idx),
        .prof_rd_addr(prof_addr), .prof_rd_data(prof_data),
        .busy(hist_busy), .done(hist_done),
        .gate_open_mask(gate_open_mask), .applied_mask(applied_mask),
        .sat_flag(hist_sat)
    );

    wire        sc_out_valid;
    wire [8:0]  sc_out_row;
    wire [7:0]  sc_out_col;
    wire [34:0] sc_out_score;

    gain_scorer u_scorer(
        .clk(clk), .rst(rst),
        .ng_start(ng_start), .ng_residual(ng_residual),
        .ng_k0(ng_k0), .ng_k1(ng_k1), .ng_k2(ng_k2),
        .ng_e0(ng_e0), .ng_e1(ng_e1), .ng_e2(ng_e2),
        .ng_busy(ng_busy), .ng_done(ng_done), .ng_gain(ng_gain), .ng_sat(ng_sat),
        .sc_valid(rd_valid), .sc_row(rd_row), .sc_col(rd_col),
        .sc_re(rd_re), .sc_im(rd_im), .sc_gain(rd_gain),
        .out_valid(sc_out_valid), .out_row(sc_out_row), .out_col(sc_out_col),
        .out_score(sc_out_score)
    );

    ca_cfar_2d u_cfar(
        .clk(clk), .rst(rst), .frame_start(cfar_frame_start),
        .in_valid(sc_out_valid), .in_row(sc_out_row), .in_col(sc_out_col),
        .in_score(sc_out_score),
        .out_valid(cfar_valid), .out_row(cfar_row), .out_col(cfar_col),
        .out_cfar_flag(cfar_flag), .out_is_max(cfar_is_max),
        .top0_valid(top0_valid), .top0_row(top0_row), .top0_col(top0_col), .top0_score(top0_score),
        .top1_valid(top1_valid), .top1_row(top1_row), .top1_col(top1_col), .top1_score(top1_score)
    );

    always @(*) begin
        case (stat_sel)
            3'd0: stat_data = {12'd0, gate_open_mask};
            3'd1: stat_data = {12'd0, applied_mask};
            3'd2: stat_data = {1'b0, top0_score};
            3'd3: stat_data = {1'b0, top1_score};
            3'd4: stat_data = {19'd0, top0_row, top0_col};
            3'd5: stat_data = {19'd0, top1_row, top1_col};
            default: stat_data = 36'd0;
        endcase
    end
endmodule
