// Phase 7D causal history FFT, coherence gate, phase prediction, F99 symmetry gate & EMA engine.
// Bit-for-bit identical to Phase 7C bittrue_kernel.cs ExecuteHistory() over 24 reference cells.
// Pipelined for >= 100 MHz on Lattice ECP5-85F with shared 16x16 squarer and 7-bit ring indexing.
module history_ema_gate(
    input  wire               clk, rst, seq_reset,
    // Frame input interface: stream 24 reference cells (F11 signed 16-bit), then assert frame_start.
    input  wire               cell_wr_en,
    input  wire        [4:0]  cell_wr_idx,
    input  wire signed [15:0] cell_wr_re, cell_wr_im,
    input  wire               frame_start,
    input  wire        [6:0]  frame_idx, // 0..119
    // Read port for path_registration to inspect causal profile EMA BEFORE frame update.
    input  wire        [4:0]  prof_rd_addr,
    output reg  signed [19:0] prof_rd_data,
    // Status & trace outputs per frame.
    output reg                busy, done,
    output reg         [23:0] gate_open_mask,
    output reg         [23:0] applied_mask,
    output reg                sat_flag
);
    localparam [15:0] TAU_F99 = 16'd19546; // round(2.385986328125 * 2^13)

    // ROM tables initialized from Phase 7C quantized ROM words.
    reg [25:0]        coh_rom  [0:63];  // F20 coherence thresholds for count=0..48
    reg signed [19:0] init_tot [0:31];  // F12 initial total EMA (24 entries)
    reg signed [19:0] init_prf [0:31];  // F12 initial profile EMA (24 entries)
    reg [55:0]        tw_rom   [0:255]; // Q26 twiddle (same file as fft_vector)
    initial begin
        $readmemh("coh_q20.hex", coh_rom);
        $readmemh("init_total_q12.hex", init_tot);
        $readmemh("init_profile_q12.hex", init_prf);
        $readmemh("twiddle_q26.hex", tw_rom);
    end

    // Persistent causal state across frames (24 cells x 48 history frames).
    reg signed [19:0] total_ema   [0:23];
    reg signed [19:0] profile_ema [0:23];
    reg        [37:0] roll_pow    [0:23];
    reg signed [15:0] cur_re      [0:23];
    reg signed [15:0] cur_im      [0:23];

    // 48 x 24 = 1152 ring buffer (maps to 2 DP16KD EBRs).
    reg signed [15:0] hist_re [0:2047];
    reg signed [15:0] hist_im [0:2047];
    reg [5:0]  wr_slot;

    // Synchronous read port for path_registration.
    always @(posedge clk) begin
        prof_rd_data <= profile_ema[prof_rd_addr];
    end

    // Write incoming reference cells before frame_start.
    always @(posedge clk) begin
        if (cell_wr_en && cell_wr_idx < 5'd24) begin
            cur_re[cell_wr_idx] <= cell_wr_re;
            cur_im[cell_wr_idx] <= cell_wr_im;
        end
    end

    // Shared pipelined 256-pt unscaled FFT core.
    reg               fft_start;
    reg               fft_in_valid;
    reg signed [35:0] fft_in_re, fft_in_im;
    wire              fft_in_ready, fft_out_valid, fft_done, fft_ovf;
    wire signed [35:0] fft_out_re, fft_out_im;
    wire [8:0]        fft_out_idx;

    fft_vector u_hist_fft(
        .clk(clk), .rst(rst), .start(fft_start),
        .size512(1'b0), .inverse(1'b0), .unitary(1'b0),
        .in_valid(fft_in_valid), .in_re(fft_in_re), .in_im(fft_in_im),
        .in_ready(fft_in_ready),
        .out_valid(fft_out_valid), .out_ready(1'b1),
        .out_re(fft_out_re), .out_im(fft_out_im),
        .out_index(fft_out_idx),
        .done(fft_done), .overflow(fft_ovf)
    );

    // Exact ties-to-even signed rounding helpers (strictly signed arithmetic shift).
    function automatic signed [35:0] rne3_36(input signed [35:0] x);
        reg signed [35:0] q;
        begin
            q = x >>> 3;
            rne3_36 = q + (((x[2:0] > 3'd4) || ((x[2:0] == 3'd4) && q[0])) ? 36'sd1 : 36'sd0);
        end
    endfunction

    function automatic signed [17:0] rne1_18(input signed [17:0] x);
        reg signed [17:0] q;
        begin
            q = x >>> 1;
            rne1_18 = q + ((x[0] && x[1]) ? 18'sd1 : 18'sd0);
        end
    endfunction

    function automatic signed [35:0] rne13_36(input signed [35:0] x);
        reg signed [35:0] q;
        begin
            q = x >>> 13;
            rne13_36 = q + (((x[12:0] > 13'h1000) || ((x[12:0] == 13'h1000) && q[0])) ? 36'sd1 : 36'sd0);
        end
    endfunction

    function automatic signed [43:0] rne27_44(input signed [43:0] x);
        reg signed [43:0] q;
        begin
            q = x >>> 27;
            rne27_44 = q + (((x[26:0] > 27'h4000000) || ((x[26:0] == 27'h4000000) && q[0])) ? 44'sd1 : 44'sd0);
        end
    endfunction

    function automatic signed [15:0] sat16_36(input signed [35:0] x);
        sat16_36 = (x > 36'sd32767) ? 16'sd32767 : ((x < -36'sd32768) ? -16'sd32768 : x[15:0]);
    endfunction

    function automatic signed [19:0] sat20_36(input signed [35:0] x);
        sat20_36 = (x > 36'sd524287) ? 20'sd524287 : ((x < -36'sd524288) ? -20'sd524288 : x[19:0]);
    endfunction

    localparam [5:0]
        S_IDLE      = 5'd0,
        S_INIT_LOOP = 5'd1,
        S_GATE_RD   = 5'd2,
        S_GATE_MUL  = 5'd3,
        S_GATE_CMP  = 5'd4,
        S_CELL_INIT = 5'd5,
        S_CELL_SQ   = 5'd6,
        S_FFT_FEED0 = 5'd7,
        S_FFT_FEED1 = 5'd8,
        S_FFT_DRAIN = 5'd9,
        S_DIV_INIT  = 5'd10,
        S_DIV_STEP  = 5'd11,
        S_DIV_DONE  = 5'd12,
        S_COH_SQ    = 5'd13,
        S_COH_1     = 5'd14,
        S_COH_2     = 5'd15,
        S_COH_3     = 5'd16,
        S_PRED_1A   = 5'd17,
        S_PRED_1B   = 5'd18,
        S_PRED_1C   = 5'd19,
        S_PRED_2    = 5'd20,
        S_RESID     = 5'd21,
        S_EMA_SQ    = 5'd22,
        S_EMA_1     = 5'd23,
        S_EMA_2     = 5'd24,
        S_ROLL_RD   = 5'd25,
        S_ROLL_FF   = 5'd26,
        S_ROLL_SQ   = 5'd27,
        S_ROLL_WR   = 5'd28,
        S_COH_JOIN  = 6'd29,
        S_COH_DIFF  = 6'd30,
        S_DIV_ROUND = 6'd31,
        S_DIV_SIGN  = 6'd32,
        S_CELL_MUL  = 6'd33,
        S_COH_MUL   = 6'd34,
        S_EMA_MUL   = 6'd35,
        S_ROLL_MUL  = 6'd36;

    (* fsm_encoding="none" *) reg [5:0] state;

    reg [6:0]  t_cur;
    reg [5:0]  hist_cnt;
    reg [4:0]  c_idx;
    reg [8:0]  k_idx;

    // 7-bit wrap-safe ring buffer address logic.
    wire [6:0] slot_sum    = {1'b0, wr_slot} + {1'b0, k_idx[5:0]};
    wire [6:0] slot_mod    = (slot_sum >= 7'd48) ? (slot_sum - 7'd48) : slot_sum;
    wire [5:0] raw_slot    = (t_cur < 7'd48) ? k_idx[5:0] : slot_mod[5:0];
    wire [5:0] active_slot = (state == S_ROLL_RD || state == S_ROLL_FF || state == S_ROLL_SQ || state == S_ROLL_MUL || state == S_ROLL_WR) ? wr_slot : raw_slot;
    wire [10:0] rb_addr    = ({5'd0, active_slot} << 4) + ({5'd0, active_slot} << 3) + {6'd0, c_idx};

    reg signed [15:0] rb_re_q, rb_im_q;
    reg signed [15:0] nr_r, ni_r, old_re_ff, old_im_ff;
    wire rb_we = (state == S_ROLL_WR);

    always @(posedge clk) begin
        if (rb_we) begin
            hist_re[rb_addr] <= nr_r;
            hist_im[rb_addr] <= ni_r;
        end else begin
            rb_re_q <= hist_re[rb_addr];
            rb_im_q <= hist_im[rb_addr];
        end
    end

    // Shared 16s x 16s squarer pair (2 MULT18X18D instead of 8).
    reg signed [15:0] sq_in_a, sq_in_b, sq_a_ff, sq_b_ff;
    reg        [30:0] sq_a_r, sq_b_r;
    wire signed [31:0] sq_a_w = sq_a_ff * sq_a_ff;
    wire signed [31:0] sq_b_w = sq_b_ff * sq_b_ff;
    wire        [31:0] sq_sum_r = {1'b0, sq_a_r} + {1'b0, sq_b_r};

    always @(*) begin
        case (state)
            S_CELL_SQ: begin sq_in_a = nr_r;      sq_in_b = ni_r;      end
            S_COH_SQ:  begin sq_in_a = ar_r;      sq_in_b = ai_r;      end
            S_EMA_SQ:  begin sq_in_a = res_r;     sq_in_b = res_i;     end
            default:   begin sq_in_a = old_re_ff; sq_in_b = old_im_ff; end
        endcase
    end

    // Current cell registers & FFT peak tracking.
    reg [31:0] cur_pow;
    reg        coh_flag;
    reg        fft_done_seen;
    reg [7:0]  best_bin;
    reg [62:0] best_p;
    reg        best_valid;
    reg signed [35:0] best_fr, best_fi;

    // 5-stage pipelined magnitude-squared ranker on fft_out_re/im (33-bit signed -> 63-bit unsigned).
    reg        rk_v1, rk_va, rk_v2, rk_vb, rk_v3;
    reg [7:0]  rk_idx1, rk_idxa, rk_idx2, rk_idxb, rk_idx3;
    reg signed [35:0] rk_fr1, rk_fi1, rk_fra, rk_fia, rk_fr2, rk_fi2, rk_frb, rk_fib, rk_fr3, rk_fi3;
    reg signed [32:0] rk_x1, rk_y1;
    reg [31:0] abs_x1, abs_y1;
    reg [31:0] xll_2, xhl_2, xhh_2, yll_2, yhl_2, yhh_2;
    reg [62:0] mag2_x, mag2_y, mag2_3;

    // Exact restoring divider for RoundDiv(best_fr/fi, hist_cnt << 13).
    reg        div_axis;
    reg        div_neg;
    reg [5:0]  div_cnt;
    reg [35:0] div_num, div_q;
    reg [18:0] div_rem;
    reg [35:0] div_mag;
    reg signed [35:0] div_signed;
    wire [18:0] div_den = {hist_cnt, 13'd0};
    // Restoring remainder always stays below the 19-bit denominator.
    wire [19:0] div_rem_sh = {div_rem, div_num[35]};
    wire [20:0] div_sub = {1'b0, div_rem_sh} - {2'd0, div_den};
    wire div_ge = !div_sub[20];
    wire [18:0] div_rem_nx = div_ge ? div_sub[18:0] : div_rem_sh[18:0];

    reg signed [15:0] ar_r, ai_r, pred_r, pred_i, res_r, res_i;

    // Pipelined F99 gate registers (breaks 20x16 DSP + compare + 24-bit mux path).
    reg [19:0] gate_a_r, gate_b_r;
    reg [33:0] gate_lo_r;
    reg [17:0] gate_hi_r;
    wire [35:0] gate_rhs_w = {2'd0, gate_lo_r} + {gate_hi_r, 18'd0};

    // Coherence & pipelined 16s x 28s prediction registers.
    reg [31:0] cp_r;
    reg [11:0] cnt_cnt1;
    reg [23:0] cnt_cp_lo;
    reg [19:0] cnt_cp_hi;
    reg [29:0] lhs_lo;
    reg [25:0] lhs_hi;
    reg [37:0] cnt_cp, roll_pow_r;
    reg [37:0] diff_r;
    reg [42:0] lhs_r;
    reg [25:0] coh_thr_r;
    reg [63:0] right_lo_r, right_hi_r;
    reg [8:0]  phase_r;
    reg [55:0] tw_pred_q;
    reg signed [27:0] p_wr, p_wi;
    // Decompose 28-bit signed p_wr/p_wi into hi(11s)*2^17 + lo(18s non-neg).
    wire signed [10:0] wr_hi = p_wr[27:17];
    wire signed [17:0] wr_lo = {1'b0, p_wr[16:0]};
    wire signed [10:0] wi_hi = p_wi[27:17];
    wire signed [17:0] wi_lo = {1'b0, p_wi[16:0]};
    reg signed [33:0] p0_lo, p1_lo, p2_lo, p3_lo;
    reg signed [26:0] p0_hi, p1_hi, p2_hi, p3_hi;
    reg signed [43:0] p0_r, p1_r, p2_r, p3_r;
    reg signed [43:0] pr_r, pi_r;
    // Decomposed 38x26 coherence product parts (all <= 18x18 DSP ops).
    reg [35:0] cr_ll, cr_ml;
    reg [25:0] cr_lh, cr_mh;
    reg [27:0] cr_h;

    // EMA pipeline regs.
    reg signed [35:0] new_tot_r, new_prf_r;
    reg        [31:0] old_pow_r;

    always @(posedge clk) begin
        if (rst) begin
            state <= S_IDLE;
            busy <= 1'b0;
            done <= 1'b0;
            fft_start <= 1'b0;
            fft_in_valid <= 1'b0;
            wr_slot <= 6'd0;
            gate_open_mask <= 24'd0;
            applied_mask <= 24'd0;
            sat_flag <= 1'b0;
            rk_v1 <= 1'b0; rk_va <= 1'b0; rk_v2 <= 1'b0; rk_vb <= 1'b0; rk_v3 <= 1'b0;
        end else if (seq_reset) begin
            c_idx <= 5'd0;
            wr_slot <= 6'd0;
            busy <= 1'b1;
            done <= 1'b0;
            sat_flag <= 1'b0;
            gate_open_mask <= 24'd0;
            applied_mask <= 24'd0;
            state <= S_INIT_LOOP;
        end else begin
            done <= 1'b0;
            fft_start <= 1'b0;
            fft_in_valid <= 1'b0;

            // Isolate state/operand selection from the DSP multiplier.
            sq_a_ff <= sq_in_a;
            sq_b_ff <= sq_in_b;
            // Registered shared squarer output.
            sq_a_r <= sq_a_w[30:0];
            sq_b_r <= sq_b_w[30:0];

            // 5-stage FFT output magnitude-squared ranker runs continuously during S_FFT_DRAIN.
            rk_v1 <= (state == S_FFT_DRAIN) && fft_out_valid;
            if ((state == S_FFT_DRAIN) && fft_out_valid) begin
                rk_idx1 <= fft_out_idx[7:0];
                rk_fr1  <= fft_out_re;
                rk_fi1  <= fft_out_im;
                rk_x1   <= rne3_36(fft_out_re);
                rk_y1   <= rne3_36(fft_out_im);
            end
            rk_va <= rk_v1;
            if (rk_v1) begin
                rk_idxa <= rk_idx1; rk_fra <= rk_fr1; rk_fia <= rk_fi1;
                abs_x1 <= rk_x1[32] ? -rk_x1[31:0] : rk_x1[31:0];
                abs_y1 <= rk_y1[32] ? -rk_y1[31:0] : rk_y1[31:0];
            end
            rk_v2 <= rk_va;
            if (rk_va) begin
                rk_idx2 <= rk_idxa; rk_fr2 <= rk_fra; rk_fi2 <= rk_fia;
                xll_2 <= abs_x1[15:0]  * abs_x1[15:0];
                xhl_2 <= abs_x1[31:16] * abs_x1[15:0];
                xhh_2 <= abs_x1[31:16] * abs_x1[31:16];
                yll_2 <= abs_y1[15:0]  * abs_y1[15:0];
                yhl_2 <= abs_y1[31:16] * abs_y1[15:0];
                yhh_2 <= abs_y1[31:16] * abs_y1[31:16];
            end
            rk_vb <= rk_v2;
            if (rk_v2) begin
                rk_idxb <= rk_idx2; rk_frb <= rk_fr2; rk_fib <= rk_fi2;
                mag2_x <= {31'd0, xll_2} + {14'd0, xhl_2, 17'd0} + {xhh_2[30:0], 32'd0};
                mag2_y <= {31'd0, yll_2} + {14'd0, yhl_2, 17'd0} + {yhh_2[30:0], 32'd0};
            end
            rk_v3 <= rk_vb;
            if (rk_vb) begin
                rk_idx3 <= rk_idxb; rk_fr3 <= rk_frb; rk_fi3 <= rk_fib;
                mag2_3 <= mag2_x + mag2_y;
            end
            if (rk_v3) begin
                if (!best_valid || (mag2_3 > best_p)) begin
                    best_valid <= 1'b1;
                    best_p     <= mag2_3;
                    best_bin   <= rk_idx3;
                    best_fr    <= rk_fr3;
                    best_fi    <= rk_fi3;
                end
            end

            case (state)
            S_INIT_LOOP: begin
                total_ema[c_idx]   <= init_tot[c_idx];
                profile_ema[c_idx] <= init_prf[c_idx];
                roll_pow[c_idx]    <= 38'd0;
                if (c_idx == 5'd23) begin
                    busy <= 1'b0;
                    state <= S_IDLE;
                end else begin
                    c_idx <= c_idx + 5'd1;
                end
            end

            S_IDLE: begin
                if (frame_start) begin
                    busy <= 1'b1;
                    t_cur <= frame_idx;
                    hist_cnt <= (frame_idx < 7'd48) ? frame_idx[5:0] : 6'd48;
                    applied_mask <= 24'd0;
                    gate_open_mask <= 24'd0;
                    c_idx <= 5'd0;
                    if (frame_idx == 7'd0) state <= S_CELL_INIT;
                    else state <= S_GATE_RD;
                end
            end

            S_GATE_RD: begin
                gate_a_r <= total_ema[c_idx][19] ? 20'd0 : total_ema[c_idx][19:0];
                gate_b_r <= total_ema[c_idx ^ 5'd1][19] ? 20'd0 : total_ema[c_idx ^ 5'd1][19:0];
                state <= S_GATE_MUL;
            end

            S_GATE_MUL: begin
                gate_lo_r <= gate_b_r[17:0]  * TAU_F99;
                gate_hi_r <= gate_b_r[19:18] * TAU_F99;
                state <= S_GATE_CMP;
            end

            S_GATE_CMP: begin
                gate_open_mask[c_idx] <= ({3'd0, gate_a_r, 13'd0} > gate_rhs_w);
                if (c_idx == 5'd23) begin
                    c_idx <= 5'd0;
                    state <= S_CELL_INIT;
                end else begin
                    c_idx <= c_idx + 5'd1;
                    state <= S_GATE_RD;
                end
            end

            S_CELL_INIT: begin
                nr_r <= cur_re[c_idx];
                ni_r <= cur_im[c_idx];
                coh_flag <= 1'b0;
                pred_r <= 16'sd0;
                pred_i <= 16'sd0;
                fft_done_seen <= 1'b0;
                state <= S_CELL_SQ;
            end

            S_CELL_SQ: begin
                state <= S_CELL_MUL;
            end

            S_CELL_MUL: begin
                // sq_a_r/sq_b_r capture nr_r^2, ni_r^2 on this posedge; latch cur_pow on next.
                // Launch FFT right away if t_cur >= 16 while latching cur_pow in S_FFT_FEED0/S_RESID.
                if (t_cur >= 7'd16) begin
                    fft_start <= 1'b1;
                    k_idx <= 9'd0;
                    best_valid <= 1'b0;
                    best_p <= 63'd0;
                    best_bin <= 8'd0;
                    state <= S_FFT_FEED0;
                end else begin
                    state <= S_RESID;
                end
            end

            S_FFT_FEED0: begin
                if (k_idx == 9'd0) cur_pow <= sq_sum_r;
                state <= S_FFT_FEED1;
            end

            S_FFT_FEED1: begin
                fft_in_valid <= 1'b1;
                if (k_idx < {3'd0, hist_cnt}) begin
                    fft_in_re <= {{7{rb_re_q[15]}}, rb_re_q, 13'd0};
                    fft_in_im <= {{7{rb_im_q[15]}}, rb_im_q, 13'd0};
                end else begin
                    fft_in_re <= 36'sd0;
                    fft_in_im <= 36'sd0;
                end
                if (k_idx == 9'd255) begin
                    state <= S_FFT_DRAIN;
                end else begin
                    k_idx <= k_idx + 9'd1;
                    state <= S_FFT_FEED0;
                end
            end

            S_FFT_DRAIN: begin
                if (fft_done) fft_done_seen <= 1'b1;
                if (fft_done_seen && !fft_out_valid && !rk_v1 && !rk_va && !rk_v2 && !rk_vb && !rk_v3) begin
                    div_axis <= 1'b0;
                    state <= S_DIV_INIT;
                end
            end

            S_DIV_INIT: begin
                if (!div_axis) begin
                    div_neg <= best_fr[35];
                    div_num <= best_fr[35] ? -best_fr : best_fr;
                end else begin
                    div_neg <= best_fi[35];
                    div_num <= best_fi[35] ? -best_fi : best_fi;
                end
                div_q   <= 36'd0;
                div_rem <= 19'd0;
                div_cnt <= 6'd35;
                state   <= S_DIV_STEP;
            end

            S_DIV_STEP: begin
                div_rem <= div_rem_nx;
                div_q   <= {div_q[34:0], div_ge};
                div_num <= {div_num[34:0], 1'b0};
                if (div_cnt == 6'd0) state <= S_DIV_DONE;
                else div_cnt <= div_cnt - 6'd1;
            end

            S_DIV_DONE: begin
                div_mag <= div_q + (({div_rem, 1'b0} > {1'b0, div_den}) ||
                                   (({div_rem, 1'b0} == {1'b0, div_den}) && div_q[0]));
                state <= S_DIV_ROUND;
            end

            S_DIV_ROUND: begin
                div_signed <= div_neg ? -$signed(div_mag) : $signed(div_mag);
                state <= S_DIV_SIGN;
            end

            S_DIV_SIGN: begin
                begin : blk_div_sat
                    reg signed [15:0] q_sat;
                    q_sat = sat16_36(div_signed);
                    if (div_signed != {{20{q_sat[15]}}, q_sat}) sat_flag <= 1'b1;
                    if (!div_axis) begin
                        ar_r <= q_sat;
                        div_axis <= 1'b1;
                        state <= S_DIV_INIT;
                    end else begin
                        ai_r <= q_sat;
                        state <= S_COH_SQ;
                    end
                end
            end

            S_COH_SQ: begin
                state <= S_COH_MUL;
            end

            S_COH_MUL: begin
                // Shared squarer computes ar_r^2, ai_r^2 into sq_a_r, sq_b_r on this posedge.
                coh_thr_r <= coh_rom[hist_cnt];
                phase_r <= ({1'b0, best_bin} * {3'd0, hist_cnt}) << 1;
                state <= S_COH_1;
            end

            S_COH_1: begin
                cp_r <= sq_sum_r;
                cnt_cnt1 <= hist_cnt * (hist_cnt - 6'd1);
                roll_pow_r <= roll_pow[c_idx];
                tw_pred_q <= tw_rom[phase_r[7:0]];
                state <= S_COH_2;
            end

            S_COH_2: begin
                // Register exact unsigned partial products before carry propagation.
                cnt_cp_lo <= hist_cnt * cp_r[17:0];
                cnt_cp_hi <= hist_cnt * cp_r[31:18];
                lhs_lo <= cnt_cnt1 * cp_r[17:0];
                lhs_hi <= cnt_cnt1 * cp_r[31:18];
                state <= S_COH_JOIN;
            end

            S_COH_JOIN: begin
                cnt_cp <= {14'd0, cnt_cp_lo} + {cnt_cp_hi, 18'd0};
                lhs_r <= {13'd0, lhs_lo} + {lhs_hi, 18'd0};
                state <= S_COH_DIFF;
            end

            S_COH_DIFF: begin
                diff_r <= (roll_pow_r > cnt_cp) ? (roll_pow_r - cnt_cp) : 38'd0;
                state <= S_COH_3;
            end

            S_COH_3: begin
                cr_ll <= diff_r[17:0]  * coh_thr_r[17:0];
                cr_lh <= diff_r[17:0]  * coh_thr_r[25:18];
                cr_ml <= diff_r[35:18] * coh_thr_r[17:0];
                cr_mh <= diff_r[35:18] * coh_thr_r[25:18];
                cr_h  <= diff_r[37:36] * coh_thr_r;
                p_wr <= phase_r[8] ? -$signed(tw_pred_q[55:28]) : $signed(tw_pred_q[55:28]);
                p_wi <= phase_r[8] ? -$signed(tw_pred_q[27:0])  : $signed(tw_pred_q[27:0]);
                state <= S_PRED_1A;
            end

            S_PRED_1A: begin
                right_lo_r <= {28'd0, cr_ll} + {20'd0, cr_lh, 18'd0} + {10'd0, cr_ml, 18'd0};
                right_hi_r <= {2'd0, cr_mh, 36'd0} + {cr_h, 36'd0};
                // Single-DSP <=16x18 sub-products for phase prediction.
                p0_lo <= ar_r * wr_lo;
                p0_hi <= ar_r * wr_hi;
                p1_lo <= ai_r * wi_lo;
                p1_hi <= ai_r * wi_hi;
                p2_lo <= ar_r * wi_lo;
                p2_hi <= ar_r * wi_hi;
                p3_lo <= ai_r * wr_lo;
                p3_hi <= ai_r * wr_hi;
                state <= S_PRED_1B;
            end

            S_PRED_1B: begin
                coh_flag <= ({1'b0, lhs_r, 20'd0} > (right_lo_r + right_hi_r));
                p0_r <= $signed({{10{p0_lo[33]}}, p0_lo}) + $signed({p0_hi, 17'd0});
                p1_r <= $signed({{10{p1_lo[33]}}, p1_lo}) + $signed({p1_hi, 17'd0});
                p2_r <= $signed({{10{p2_lo[33]}}, p2_lo}) + $signed({p2_hi, 17'd0});
                p3_r <= $signed({{10{p3_lo[33]}}, p3_lo}) + $signed({p3_hi, 17'd0});
                state <= S_PRED_1C;
            end

            S_PRED_1C: begin
                pr_r <= p0_r + p1_r;
                pi_r <= p3_r - p2_r;
                state <= S_PRED_2;
            end

            S_PRED_2: begin
                begin : blk_pred_sat
                    reg signed [43:0] r_pr, r_pi;
                    reg signed [15:0] s_pr, s_pi;
                    r_pr = rne27_44(pr_r);
                    r_pi = rne27_44(pi_r);
                    s_pr = sat16_36(r_pr[35:0]);
                    s_pi = sat16_36(r_pi[35:0]);
                    if (r_pr != {{28{s_pr[15]}}, s_pr} || r_pi != {{28{s_pi[15]}}, s_pi}) sat_flag <= 1'b1;
                    pred_r <= s_pr;
                    pred_i <= s_pi;
                end
                state <= S_RESID;
            end

            S_RESID: begin
                if (t_cur < 7'd16) cur_pow <= sq_sum_r;
                begin : blk_resid
                    reg signed [17:0] sub_r, sub_i, rn_r, rn_i;
                    reg signed [15:0] s_rr, s_ri;
                    sub_r = $signed({{2{nr_r[15]}}, nr_r}) - (coh_flag ? $signed({pred_r[15], pred_r, 1'b0}) : 18'sd0);
                    sub_i = $signed({{2{ni_r[15]}}, ni_r}) - (coh_flag ? $signed({pred_i[15], pred_i, 1'b0}) : 18'sd0);
                    rn_r  = rne1_18(sub_r);
                    rn_i  = rne1_18(sub_i);
                    s_rr  = (rn_r > 18'sd32767) ? 16'sd32767 : ((rn_r < -18'sd32768) ? -16'sd32768 : rn_r[15:0]);
                    s_ri  = (rn_i > 18'sd32767) ? 16'sd32767 : ((rn_i < -18'sd32768) ? -16'sd32768 : rn_i[15:0]);
                    if (rn_r != $signed({{2{s_rr[15]}}, s_rr}) || rn_i != $signed({{2{s_ri[15]}}, s_ri})) sat_flag <= 1'b1;
                    res_r <= s_rr;
                    res_i <= s_ri;
                end
                if (coh_flag && gate_open_mask[c_idx]) applied_mask[c_idx] <= 1'b1;
                state <= S_EMA_SQ;
            end

            S_EMA_SQ: begin
                state <= S_EMA_MUL;
            end

            S_EMA_MUL: begin
                // Shared squarer captures res_r^2, res_i^2 into sq_a_r, sq_b_r on this posedge.
                state <= S_EMA_1;
            end

            S_EMA_1: begin
                begin : blk_ema_prep
                    reg [33:0] sp;
                    reg signed [35:0] t7, p7;
                    sp = gate_open_mask[c_idx] ? {sq_sum_r, 2'd0} : {2'd0, cur_pow};
                    t7 = ($signed({{13{total_ema[c_idx][19]}}, total_ema[c_idx], 3'd0})
                        - $signed({{16{total_ema[c_idx][19]}}, total_ema[c_idx]})) <<< 10;
                    p7 = ($signed({{13{profile_ema[c_idx][19]}}, profile_ema[c_idx], 3'd0})
                        - $signed({{16{profile_ema[c_idx][19]}}, profile_ema[c_idx]})) <<< 10;
                    new_tot_r <= t7 + $signed({4'd0, cur_pow});
                    new_prf_r <= p7 + $signed({2'd0, sp}) - 36'sd4194304;
                end
                state <= S_EMA_2;
            end

            S_EMA_2: begin
                begin : blk_ema_sat
                    reg signed [35:0] rt, rp;
                    reg signed [19:0] st, sp;
                    rt = rne13_36(new_tot_r);
                    rp = rne13_36(new_prf_r);
                    st = sat20_36(rt);
                    sp = sat20_36(rp);
                    if (rt != $signed({{16{st[19]}}, st}) || rp != $signed({{16{sp[19]}}, sp})) sat_flag <= 1'b1;
                    total_ema[c_idx]   <= st;
                    profile_ema[c_idx] <= sp;
                end
                state <= S_ROLL_RD;
            end

            S_ROLL_RD: begin
                // EBR reads evicted (hist_re, hist_im) at wr_slot on this posedge -> rb_re_q, rb_im_q.
                state <= S_ROLL_FF;
            end

            S_ROLL_FF: begin
                // Isolate EBR output into fabric FFs before squarer.
                old_re_ff <= rb_re_q;
                old_im_ff <= rb_im_q;
                state <= S_ROLL_SQ;
            end

            S_ROLL_SQ: begin
                state <= S_ROLL_MUL;
            end

            S_ROLL_MUL: begin
                // Shared squarer captures old_re_ff^2, old_im_ff^2 into sq_a_r, sq_b_r on this posedge.
                state <= S_ROLL_WR;
            end

            S_ROLL_WR: begin
                if (t_cur >= 7'd48)
                    roll_pow[c_idx] <= roll_pow[c_idx] + {6'd0, cur_pow} - {6'd0, sq_sum_r};
                else
                    roll_pow[c_idx] <= roll_pow[c_idx] + {6'd0, cur_pow};

                if (c_idx == 5'd23) begin
                    wr_slot <= (wr_slot == 6'd47) ? 6'd0 : (wr_slot + 6'd1);
                    busy <= 1'b0;
                    done <= 1'b1;
                    state <= S_IDLE;
                end else begin
                    c_idx <= c_idx + 5'd1;
                    state <= S_CELL_INIT;
                end
            end

            default: state <= S_IDLE;
            endcase
        end
    end
endmodule
