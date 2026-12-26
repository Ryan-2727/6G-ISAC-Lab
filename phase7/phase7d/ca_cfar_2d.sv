// Phase 7D streaming 11x11 96-cell 2D CA-CFAR + 5x5 local-maximum + Top-2 peak selector.
// Exact Phase 7C integer arithmetic:
//   score: unsigned 35-bit (F20), 96-cell training sum S: unsigned 42-bit (F20),
//   CFAR threshold: (cut << 24) > (S * 1689368)  (strict inequality, coeff F24).
//   Valid CUT region: rows [5..506], cols [5..250] (trim=5 on 512x256 RD map).
//   Tie-breaking for Top-2 peaks: strictly greater score wins; equal score keeps smaller raster index.
module ca_cfar_2d(
    input  wire        clk, rst, frame_start,
    input  wire        in_valid,
    input  wire [8:0]  in_row,
    input  wire [7:0]  in_col,
    input  wire [34:0] in_score,
    // Per-CUT streaming output (latency = 9 cycles after (cut_r+5, cut_c+5) enters).
    output reg         out_valid,
    output reg  [8:0]  out_row,
    output reg  [7:0]  out_col,
    output reg         out_cfar_flag,
    output reg         out_is_max,
    // Frame-end Top-2 candidate peaks (matching Phase 7C N_CANDIDATES=2).
    output reg         top0_valid,
    output reg  [8:0]  top0_row,
    output reg  [7:0]  top0_col,
    output reg  [34:0] top0_score,
    output reg         top1_valid,
    output reg  [8:0]  top1_row,
    output reg  [7:0]  top1_col,
    output reg  [34:0] top1_score
);
    localparam [20:0] CFAR_COEFF = 21'd1689368; // round(0.10069417125220959 * 2^24)

    // 11 row line buffers (256 x 35) + 1 column-11 sum buffer (256 x 39).
    reg [34:0] lb0  [0:255], lb1  [0:255], lb2  [0:255], lb3  [0:255];
    reg [34:0] lb4  [0:255], lb5  [0:255], lb6  [0:255], lb7  [0:255];
    reg [34:0] lb8  [0:255], lb9  [0:255], lb10 [0:255];
    reg [38:0] cs11_ram [0:255];

    // Stage 1: EBR synchronous read outputs.
    reg        v_s1;
    reg [8:0]  r_s1;
    reg [7:0]  c_s1;
    reg [34:0] din_s1;
    reg [34:0] rd0, rd1, rd2, rd3, rd4, rd5, rd6, rd7, rd8, rd9, rd10;
    reg [38:0] cs11_old;

    // Stage 2: fabric FF isolation of line-buffer EBR outputs (breaks 4.1 ns EBR -> adder path).
    reg        v_s2;
    reg [8:0]  r_s2;
    reg [7:0]  c_s2;
    reg [38:0] col11_s2;
    reg [34:0] g0_s2, g1_s2, g2_s2, g3_s2, g4_s2; // rows r-3 .. r-7 (5 guard rows)

    // Stage 2B: col5 sum computed from fabric FFs (aligned with col11_s2b).
    reg        v_s2b;
    reg [8:0]  r_s2b;
    reg [7:0]  c_s2b;
    reg [38:0] col11_s2b;
    reg [37:0] col5_s2b;
    reg [34:0] g0_s2b, g1_s2b, g2_s2b, g3_s2b, g4_s2b;

    // Next-cycle writeback values computed from Stage 1 EBR outputs.
    wire [38:0] cs11_base = (r_s1 == 9'd0) ? 39'd0 : cs11_old;
    wire [38:0] cs11_evict = (r_s1 >= 9'd11) ? {4'd0, rd10} : 39'd0;
    wire [38:0] cs11_next = cs11_base + {4'd0, din_s1} - cs11_evict;
    wire [36:0] g_sum_a = {2'd0, g0_s2} + {2'd0, g1_s2};
    wire [36:0] g_sum_b = {2'd0, g2_s2} + {2'd0, g3_s2};
    wire [37:0] col5_from_ff = {1'b0, g_sum_a} + {1'b0, g_sum_b} + {3'd0, g4_s2};

    always @(posedge clk) begin
        if (in_valid) begin
            rd0      <= lb0[in_col];
            rd1      <= lb1[in_col];
            rd2      <= lb2[in_col];
            rd3      <= lb3[in_col];
            rd4      <= lb4[in_col];
            rd5      <= lb5[in_col];
            rd6      <= lb6[in_col];
            rd7      <= lb7[in_col];
            rd8      <= lb8[in_col];
            rd9      <= lb9[in_col];
            rd10     <= lb10[in_col];
            cs11_old <= cs11_ram[in_col];
        end
        if (v_s1) begin
            lb0[c_s1]      <= din_s1;
            lb1[c_s1]      <= rd0;
            lb2[c_s1]      <= rd1;
            lb3[c_s1]      <= rd2;
            lb4[c_s1]      <= rd3;
            lb5[c_s1]      <= rd4;
            lb6[c_s1]      <= rd5;
            lb7[c_s1]      <= rd6;
            lb8[c_s1]      <= rd7;
            lb9[c_s1]      <= rd8;
            lb10[c_s1]     <= rd9;
            cs11_ram[c_s1] <= cs11_next;
        end
    end

    // Horizontal shift registers for 11-wide outer window and 5-wide guard/local-max window.
    reg [38:0] cs11_sr [0:10];
    reg [37:0] cs5_sr  [0:7];
    reg [34:0] win_g0  [0:7], win_g1 [0:7], win_g2 [0:7], win_g3 [0:7], win_g4 [0:7];
    reg [41:0] win11_acc;

    // Stages W and A: split horizontal delta, accumulator and training subtraction.
    reg v_w, v_a;
    reg [8:0] r_w, cut_r_a;
    reg [7:0] c_w, cut_c_a;
    reg [34:0] cut_w, cut_a;
    reg max_w, max_a;
    reg [41:0] delta_w, outer_a;
    reg [39:0] guard_pair0_w, guard_pair1_w;
    reg [37:0] guard_last_w;
    reg [40:0] guard_a;

    // Stage 3: training sum.
    reg        v_s3;
    reg [8:0]  cut_r_s3;
    reg [7:0]  cut_c_s3;
    reg [34:0] cut_s3;
    reg [41:0] train_sum_s3;
    reg        max_ok_s3;

    // Stage 4 & 5: pipelined 42x21 unsigned threshold multiply (3 MULT18X18D).
    // Split 42-bit train_sum into 3 x 14-bit chunks (or 18 + 18 + 6) x 21-bit (18 + 3) ->
    // Even simpler: 42 = 18 + 18 + 6, coeff = 21'd1689368 = {3'd6, 18'd116504}.
    // Wait: (s_lo18 * c_lo18), (s_mid18 * c_lo18), (s_hi6 * c_lo18) + (s * 6 << 18).
    // Only 3 unsigned MULT18X18D! (c_hi = 3'd6 = 4 + 2 -> shift-add, 0 DSPs!)
    reg        v_s4, v_s4b, v_s5;
    reg [8:0]  cut_r_s4, cut_r_s4b, cut_r_s5;
    reg [7:0]  cut_c_s4, cut_c_s4b, cut_c_s5;
    reg [34:0] cut_s4, cut_s4b, cut_s5;
    reg        max_ok_s4, max_ok_s4b, max_ok_s5;

    reg [35:0] tp0_s4, tp1_s4;
    reg [23:0] tp2_s4;
    reg [44:0] tp_hi_s4; // train_sum * 6 (shift-add, exact!)
    reg [62:0] thresh_lo_s4b, thresh_hi_s4b, thresh_s5;

    wire [17:0] s_lo  = train_sum_s3[17:0];
    wire [17:0] s_mid = train_sum_s3[35:18];
    wire [5:0]  s_hi  = train_sum_s3[41:36];
    localparam [17:0] C_LO = 18'd116504; // 1689368 - (6 << 18) = 1689368 - 1572864 = 116504

    // Compute 5x5 local max combinationally at Stage 2 -> registered at Stage 3.
    // Valid CUT at Stage 2 (when v_s2 & r_s2 >= 10 & c_s2 >= 10) is win_g2[4] (col c_s2-5, row r_s2-5).
    // Wait: cs5_sr[0] holds previous column c_s2-1, so c_s2-3..c_s2-7 are indices [2..6]!
    // And win_g0..g4[2..6] hold cols c_s2-3..c_s2-7, rows r_s2-3..r_s2-7!
    wire [34:0] cut_cand = win_g2[4];
    reg is_max_comb;
    integer col_i;
    always @(*) begin
        is_max_comb = 1'b1;
        for (col_i = 2; col_i <= 6; col_i = col_i + 1) begin
            if (win_g0[col_i] > cut_cand) is_max_comb = 1'b0;
            if (win_g1[col_i] > cut_cand) is_max_comb = 1'b0;
            if (win_g2[col_i] > cut_cand) is_max_comb = 1'b0;
            if (win_g3[col_i] > cut_cand) is_max_comb = 1'b0;
            if (win_g4[col_i] > cut_cand) is_max_comb = 1'b0;
        end
    end

    wire [41:0] win11_next = ((c_w == 8'd0) ? 42'd0 : win11_acc) + delta_w;

    wire [58:0] cut_scaled_s5 = {cut_s5, 24'd0};
    wire        cfar_hit_s5   = ({4'd0, cut_scaled_s5} > thresh_s5);

    integer idx;
    always @(posedge clk) begin
        if (rst || frame_start) begin
            v_s1 <= 1'b0; v_s2 <= 1'b0; v_s2b <= 1'b0; v_w <= 1'b0; v_a <= 1'b0; v_s3 <= 1'b0; v_s4 <= 1'b0; v_s4b <= 1'b0; v_s5 <= 1'b0;
            out_valid <= 1'b0;
            out_cfar_flag <= 1'b0;
            out_is_max <= 1'b0;
            win11_acc <= 42'd0;
            top0_valid <= 1'b0; top0_row <= 9'd0; top0_col <= 8'd0; top0_score <= 35'd0;
            top1_valid <= 1'b0; top1_row <= 9'd0; top1_col <= 8'd0; top1_score <= 35'd0;
        end else begin
            // Stage 0 -> Stage 1
            v_s1   <= in_valid;
            r_s1   <= in_row;
            c_s1   <= in_col;
            din_s1 <= in_score;

            // Stage 1 -> Stage 2: isolate EBR outputs into FFs.
            v_s2     <= v_s1;
            r_s2     <= r_s1;
            c_s2     <= c_s1;
            col11_s2 <= cs11_next;
            g0_s2    <= rd2;
            g1_s2    <= rd3;
            g2_s2    <= rd4;
            g3_s2    <= rd5;
            g4_s2    <= rd6;

            // Stage 2 -> Stage 2B: compute col5 sum from fabric FFs.
            v_s2b     <= v_s2;
            r_s2b     <= r_s2;
            c_s2b     <= c_s2;
            col11_s2b <= col11_s2;
            col5_s2b  <= col5_from_ff;
            g0_s2b    <= g0_s2;
            g1_s2b    <= g1_s2;
            g2_s2b    <= g2_s2;
            g3_s2b    <= g3_s2;
            g4_s2b    <= g4_s2;

            // Stage 2B -> Stage 3: update horizontal shift registers and window sums.
            v_w <= v_s2b;
            if (v_s2b) begin
                delta_w <= {3'd0, col11_s2b} - ((c_s2b >= 8'd11) ? {3'd0, cs11_sr[10]} : 42'd0);
                r_w <= r_s2b;
                c_w <= c_s2b;
                cut_w <= cut_cand;
                max_w <= is_max_comb;
                guard_pair0_w <= {2'd0, cs5_sr[2]} + {2'd0, cs5_sr[3]};
                guard_pair1_w <= {2'd0, cs5_sr[4]} + {2'd0, cs5_sr[5]};
                guard_last_w <= cs5_sr[6];
                for (idx = 10; idx > 0; idx = idx - 1) cs11_sr[idx] <= cs11_sr[idx-1];
                cs11_sr[0] <= col11_s2b;

                for (idx = 7; idx > 0; idx = idx - 1) begin
                    cs5_sr[idx] <= cs5_sr[idx-1];
                    win_g0[idx] <= win_g0[idx-1];
                    win_g1[idx] <= win_g1[idx-1];
                    win_g2[idx] <= win_g2[idx-1];
                    win_g3[idx] <= win_g3[idx-1];
                    win_g4[idx] <= win_g4[idx-1];
                end
                cs5_sr[0] <= col5_s2b;
                win_g0[0] <= g0_s2b;
                win_g1[0] <= g1_s2b;
                win_g2[0] <= g2_s2b;
                win_g3[0] <= g3_s2b;
                win_g4[0] <= g4_s2b;

            end

            v_a <= v_w && (r_w >= 9'd10) && (c_w >= 8'd10);
            if (v_w) begin
                win11_acc <= win11_next;
                outer_a <= win11_next;
                guard_a <= {1'b0, guard_pair0_w} + {1'b0, guard_pair1_w} + {3'd0, guard_last_w};
                cut_r_a <= r_w - 9'd5;
                cut_c_a <= c_w - 8'd5;
                cut_a <= cut_w;
                max_a <= max_w;
            end
            v_s3 <= v_a;
            cut_r_s3 <= cut_r_a;
            cut_c_s3 <= cut_c_a;
            cut_s3 <= cut_a;
            max_ok_s3 <= max_a;
            train_sum_s3 <= outer_a - {1'b0, guard_a};

            // Stage 3 -> Stage 4: partial products of train_sum_s3 * 1689368.
            v_s4      <= v_s3;
            cut_r_s4  <= cut_r_s3;
            cut_c_s4  <= cut_c_s3;
            cut_s4    <= cut_s3;
            max_ok_s4 <= max_ok_s3;
            tp0_s4    <= s_lo  * C_LO;
            tp1_s4    <= s_mid * C_LO;
            tp2_s4    <= s_hi  * C_LO;
            tp_hi_s4  <= ({1'b0, train_sum_s3, 2'd0}) + ({2'd0, train_sum_s3, 1'b0}); // * 6

            // Register the two sums before the final 63-bit carry propagation.
            v_s4b <= v_s4;
            cut_r_s4b <= cut_r_s4;
            cut_c_s4b <= cut_c_s4;
            cut_s4b <= cut_s4;
            max_ok_s4b <= max_ok_s4;
            thresh_lo_s4b <= {27'd0, tp0_s4} + {9'd0, tp1_s4, 18'd0};
            thresh_hi_s4b <= {3'd0, tp2_s4, 36'd0} + {tp_hi_s4, 18'd0};
            v_s5 <= v_s4b;
            cut_r_s5 <= cut_r_s4b;
            cut_c_s5 <= cut_c_s4b;
            cut_s5 <= cut_s4b;
            max_ok_s5 <= max_ok_s4b;
            thresh_s5 <= thresh_lo_s4b + thresh_hi_s4b;

            // Stage 5 -> Output & Top-2 peak tracker.
            out_valid     <= v_s5;
            out_row       <= cut_r_s5;
            out_col       <= cut_c_s5;
            out_cfar_flag <= v_s5 && cfar_hit_s5;
            out_is_max    <= v_s5 && max_ok_s5;

            if (v_s5 && cfar_hit_s5 && max_ok_s5) begin
                if (!top0_valid || (cut_s5 > top0_score)) begin
                    top1_valid <= top0_valid;
                    top1_row   <= top0_row;
                    top1_col   <= top0_col;
                    top1_score <= top0_score;
                    top0_valid <= 1'b1;
                    top0_row   <= cut_r_s5;
                    top0_col   <= cut_c_s5;
                    top0_score <= cut_s5;
                end else if (!top1_valid || (cut_s5 > top1_score)) begin
                    top1_valid <= 1'b1;
                    top1_row   <= cut_r_s5;
                    top1_col   <= cut_c_s5;
                    top1_score <= cut_s5;
                end
            end
        end
    end
endmodule
