`timescale 1ns/1ps
// End-to-end bit-true verification of asym_f99_top against Phase 7C C#/Python reference:
//   Phase 1: 120-frame causal history FFT + coherence + prediction + F99 + EMA + 3-path registration.
//   Phase 2: 5,632 near-zero-Doppler background gain reciprocals (all 512x11 cells).
//   Phase 3: Full 512x256 RD cell scoring + 11x11 96-cell 2D CA-CFAR + 5x5 local-max + Top-2 peaks.
module tb_asym_f99;
    reg clk = 0; always #5 clk = ~clk;
    reg rst = 1, seq_reset = 0;

    reg               ref_wr_en = 0;
    reg        [4:0]  ref_wr_idx = 0;
    reg signed [15:0] ref_wr_re = 0, ref_wr_im = 0;
    reg               frame_start = 0;
    reg        [6:0]  frame_idx = 0;
    wire              reg_done, hist_done, hist_sat;
    wire       [6:0]  reg_h0, reg_h1, reg_h2;

    reg               ng_start = 0;
    reg        [3:0]  ng_d_idx = 0;
    reg        [23:0] ng_residual = 0;
    reg        [20:0] ng_k0 = 0, ng_k1 = 0, ng_k2 = 0;
    wire              ng_busy, ng_done, ng_sat;
    wire       [20:0] ng_gain;

    reg               cfar_frame_start = 0;
    reg               rd_valid = 0;
    reg        [8:0]  rd_row = 0;
    reg        [7:0]  rd_col = 0;
    reg signed [17:0] rd_re = 0, rd_im = 0;
    reg        [20:0] rd_gain = 0;
    wire              cfar_valid, cfar_flag, cfar_is_max, top0_valid, top1_valid;
    wire       [8:0]  cfar_row;
    wire       [7:0]  cfar_col;
    reg        [2:0]  stat_sel = 0;
    wire       [35:0] stat_data;

    asym_f99_top dut(
        .clk(clk), .rst(rst), .seq_reset(seq_reset),
        .ref_wr_en(ref_wr_en), .ref_wr_idx(ref_wr_idx), .ref_wr_re(ref_wr_re), .ref_wr_im(ref_wr_im),
        .frame_start(frame_start), .frame_idx(frame_idx),
        .reg_done(reg_done), .reg_h0(reg_h0), .reg_h1(reg_h1), .reg_h2(reg_h2),
        .hist_done(hist_done), .hist_sat(hist_sat),
        .ng_start(ng_start), .ng_d_idx(ng_d_idx), .ng_residual(ng_residual),
        .ng_k0(ng_k0), .ng_k1(ng_k1), .ng_k2(ng_k2),
        .ng_busy(ng_busy), .ng_done(ng_done), .ng_sat(ng_sat), .ng_gain(ng_gain),
        .cfar_frame_start(cfar_frame_start),
        .rd_valid(rd_valid), .rd_row(rd_row), .rd_col(rd_col),
        .rd_re(rd_re), .rd_im(rd_im), .rd_gain(rd_gain),
        .cfar_valid(cfar_valid), .cfar_row(cfar_row), .cfar_col(cfar_col),
        .cfar_flag(cfar_flag), .cfar_is_max(cfar_is_max),
        .top0_valid(top0_valid), .top1_valid(top1_valid),
        .stat_sel(stat_sel), .stat_data(stat_data)
    );

    reg [31:0]  ref_in    [0:2879];
    reg [23:0]  exp_h     [0:119];
    reg [47:0]  exp_flags [0:119];
    reg [91:0]  ng_in     [0:5631];
    reg [23:0]  ng_exp    [0:5631];
    reg [59:0]  rd_in     [0:131071];
    reg [3:0]   cfar_exp  [0:123491];
    reg [55:0]  top2_exp  [0:1];

    integer t, c, r, col, idx;
    integer err_h = 0, err_open = 0, err_app = 0, err_ng = 0, err_cfar = 0, err_max = 0, err_top = 0;
    integer cfar_checked = 0;
    integer cyc_total = 0, reg_cyc_max = 0, hist_cyc_max = 0, ng_cyc_total = 0, cfar_cyc_total = 0;
    integer mark_cyc;

    always @(posedge clk) cyc_total <= cyc_total + 1;

    // Monitor streaming CFAR outputs continuously during Phase 3.
    always @(posedge clk) begin
        if (!rst && cfar_valid) begin
            idx = (cfar_row - 5) * 246 + (cfar_col - 5);
            if (cfar_flag !== cfar_exp[idx][1]) begin
                if (err_cfar < 8)
                    $display("CFAR flag mismatch at (%0d,%0d): got=%b exp=%b", cfar_row, cfar_col, cfar_flag, cfar_exp[idx][1]);
                err_cfar = err_cfar + 1;
            end
            if (cfar_is_max !== cfar_exp[idx][0]) begin
                if (err_max < 8)
                    $display("CFAR max mismatch at (%0d,%0d): got=%b exp=%b", cfar_row, cfar_col, cfar_is_max, cfar_exp[idx][0]);
                err_max = err_max + 1;
            end
            cfar_checked = cfar_checked + 1;
        end
    end

    reg [23:0] got_open, got_app;
    reg [34:0] got_s0, got_s1;
    reg [16:0] got_rc0, got_rc1;

    initial begin
        $readmemh("work/rtl/adapt_ref_in.hex", ref_in);
        $readmemh("work/rtl/adapt_exp_h.hex", exp_h);
        $readmemh("work/rtl/adapt_exp_flags.hex", exp_flags);
        $readmemh("work/rtl/adapt_ng_in.hex", ng_in);
        $readmemh("work/rtl/adapt_ng_exp.hex", ng_exp);
        $readmemh("work/rtl/adapt_rd_in.hex", rd_in);
        $readmemh("work/rtl/adapt_cfar_exp.hex", cfar_exp);
        $readmemh("work/rtl/adapt_top2_exp.hex", top2_exp);

        repeat (4) @(negedge clk);
        rst = 0;
        seq_reset = 1;
        @(negedge clk);
        seq_reset = 0;
        repeat (30) @(negedge clk); // Wait for 24-cycle init loop.

        // Phase 1: 120-frame causal history + registration trajectory.
        for (t = 0; t < 120; t = t + 1) begin
            for (c = 0; c < 24; c = c + 1) begin
                ref_wr_en  = 1'b1;
                ref_wr_idx = c[4:0];
                ref_wr_re  = ref_in[t * 24 + c][31:16];
                ref_wr_im  = ref_in[t * 24 + c][15:0];
                @(negedge clk);
            end
            ref_wr_en = 1'b0;

            mark_cyc = cyc_total;
            frame_idx   = t[6:0];
            frame_start = 1'b1;
            @(negedge clk);
            frame_start = 1'b0;

            wait (reg_done);
            if ((cyc_total - mark_cyc) > reg_cyc_max) reg_cyc_max = cyc_total - mark_cyc;
            @(negedge clk);
            if ({reg_h0, reg_h1, reg_h2} !== exp_h[t][20:0]) begin
                if (err_h < 8)
                    $display("REG mismatch t=%0d got=(%0d,%0d,%0d) exp=(%0d,%0d,%0d)",
                             t, reg_h0, reg_h1, reg_h2, exp_h[t][20:14], exp_h[t][13:7], exp_h[t][6:0]);
                err_h = err_h + 1;
            end

            mark_cyc = cyc_total;
            wait (hist_done);
            if ((cyc_total - mark_cyc) > hist_cyc_max) hist_cyc_max = cyc_total - mark_cyc;
            @(negedge clk);
            stat_sel = 3'd0; #1; got_open = stat_data[23:0];
            stat_sel = 3'd1; #1; got_app  = stat_data[23:0];
            if (got_open !== exp_flags[t][47:24]) begin
                if (err_open < 8)
                    $display("GATE mismatch t=%0d got=%06x exp=%06x", t, got_open, exp_flags[t][47:24]);
                err_open = err_open + 1;
            end
            if (got_app !== exp_flags[t][23:0]) begin
                if (err_app < 8)
                    $display("APPLIED mismatch t=%0d got=%06x exp=%06x", t, got_app, exp_flags[t][23:0]);
                err_app = err_app + 1;
            end
            if (t == 0 || t == 1 || t == 16 || t == 17 || ((t + 1) % 20 == 0)) begin
                $display("PROGRESS t=%0d cyc=%0d err_h=%0d err_open=%0d err_app=%0d", t, cyc_total, err_h, err_open, err_app);
                $fflush();
            end
        end
        $display("ADAPT_HISTORY frames=120 err_h=%0d err_open=%0d err_app=%0d hist_sat=%0d max_reg_cyc=%0d max_hist_cyc=%0d",
                 err_h, err_open, err_app, hist_sat, reg_cyc_max, hist_cyc_max);
        $fflush();

        // Phase 2: All 5,632 near-gain reciprocals.
        mark_cyc = cyc_total;
        for (idx = 0; idx < 5632; idx = idx + 1) begin
            ng_d_idx    = ng_in[idx][90:87];
            ng_residual = ng_in[idx][86:63];
            ng_k0       = ng_in[idx][62:42];
            ng_k1       = ng_in[idx][41:21];
            ng_k2       = ng_in[idx][20:0];
            ng_start    = 1'b1;
            @(negedge clk);
            ng_start    = 1'b0;
            wait (ng_done);
            @(negedge clk);
            if (ng_gain !== ng_exp[idx][20:0]) begin
                if (err_ng < 8)
                    $display("NG mismatch idx=%0d got=%0d exp=%0d sat=%b", idx, ng_gain, ng_exp[idx][20:0], ng_sat);
                err_ng = err_ng + 1;
            end
        end
        ng_cyc_total = cyc_total - mark_cyc;
        $display("ADAPT_NEAR_GAIN cells=5632 err_ng=%0d total_cyc=%0d", err_ng, ng_cyc_total);

        // Phase 3: Full 512x256 RD scorer -> 2D CA-CFAR stream.
        cfar_frame_start = 1'b1;
        @(negedge clk);
        cfar_frame_start = 1'b0;
        mark_cyc = cyc_total;
        for (r = 0; r < 512; r = r + 1) begin
            for (col = 0; col < 256; col = col + 1) begin
                idx      = r * 256 + col;
                rd_valid = 1'b1;
                rd_row   = r[8:0];
                rd_col   = col[7:0];
                rd_re    = rd_in[idx][56:39];
                rd_im    = rd_in[idx][38:21];
                rd_gain  = rd_in[idx][20:0];
                @(negedge clk);
            end
        end
        rd_valid = 1'b0;
        repeat (16) @(negedge clk);
        cfar_cyc_total = cyc_total - mark_cyc;

        // Verify Top-2 peaks via readback mux.
        stat_sel = 3'd2; #1; got_s0  = stat_data[34:0];
        stat_sel = 3'd3; #1; got_s1  = stat_data[34:0];
        stat_sel = 3'd4; #1; got_rc0 = stat_data[16:0];
        stat_sel = 3'd5; #1; got_rc1 = stat_data[16:0];
        if ({top0_valid, got_rc0, got_s0} !== top2_exp[0][52:0]) begin
            $display("TOP0 mismatch got=(v=%b r=%0d c=%0d s=%0d) exp=(v=%b r=%0d c=%0d s=%0d)",
                     top0_valid, got_rc0[16:8], got_rc0[7:0], got_s0,
                     top2_exp[0][52], top2_exp[0][51:43], top2_exp[0][42:35], top2_exp[0][34:0]);
            err_top = err_top + 1;
        end
        if ({top1_valid, got_rc1, got_s1} !== top2_exp[1][52:0]) begin
            $display("TOP1 mismatch got=(v=%b r=%0d c=%0d s=%0d) exp=(v=%b r=%0d c=%0d s=%0d)",
                     top1_valid, got_rc1[16:8], got_rc1[7:0], got_s1,
                     top2_exp[1][52], top2_exp[1][51:43], top2_exp[1][42:35], top2_exp[1][34:0]);
            err_top = err_top + 1;
        end

        $display("ADAPT_CFAR checked=%0d err_cfar=%0d err_max=%0d err_top=%0d total_cyc=%0d",
                 cfar_checked, err_cfar, err_max, err_top, cfar_cyc_total);
        if (err_h || err_open || err_app || hist_sat || err_ng || err_cfar || err_max || err_top || cfar_checked != 123492)
            $fatal(1, "Adaptive chain RTL verification failed");
        $finish;
    end
endmodule
