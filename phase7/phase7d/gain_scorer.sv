// Phase 7D exact integer background gain reciprocal & RD cell scorer.
// Matches Phase 7C IntegerScorer:
//   Near-gain denominator (46-bit unsigned F38):
//     den = (residual << 20) + k0*e0 + k1*e1 + k2*e2
//   Gain reciprocal (21-bit unsigned F20, ties-to-even, clipped to 2^21-1):
//     gain = round_div_positive(2^58, den)
//   Cell score (35-bit unsigned F20, ties-to-even):
//     power = re^2 + im^2  (36-bit unsigned F22)
//     score = round_shift(power * gain, 22)
module gain_scorer(
    input  wire               clk, rst,
    // Near-gain reciprocal engine (serial denominator, quotient, rounding and saturation).
    input  wire               ng_start,
    input  wire        [23:0] ng_residual, // F18
    input  wire        [20:0] ng_k0, ng_k1, ng_k2, // F20
    input  wire        [23:0] ng_e0, ng_e1, ng_e2, // F18
    output reg                ng_busy,
    output reg                ng_done,
    output reg         [20:0] ng_gain,     // F20
    output reg                ng_sat,
    // Streaming II=1 cell scorer (latency = 5 cycles).
    input  wire               sc_valid,
    input  wire        [8:0]  sc_row,
    input  wire        [7:0]  sc_col,
    input  wire signed [17:0] sc_re, sc_im, // F11
    input  wire        [20:0] sc_gain,      // F20
    output reg                out_valid,
    output reg         [8:0]  out_row,
    output reg         [7:0]  out_col,
    output reg         [34:0] out_score     // F20
);
    // -------------------------------------------------------------------------
    // Part 1: Near-gain denominator + exact 2^58 / den ties-to-even divider.
    // -------------------------------------------------------------------------
    localparam [2:0] NG_IDLE = 3'd0, NG_MUL1 = 3'd1, NG_MUL2 = 3'd2, NG_DIV = 3'd3, NG_ROUND = 3'd4,
                     NG_ROUND_ADD = 3'd5, NG_SAT = 3'd6, NG_ACC = 3'd7;
    (* fsm_encoding="none" *) reg [2:0] ng_state;

    // 21x24 unsigned multiply decomposed into 18x18 + 18x6 + 3x24 for 100+ MHz Fmax.
    // Reuse ONE 21x24 multiplier sequentially over 3 paths (p=0,1,2) -> only 2 DSPs total!
    reg [1:0]  ng_path;
    reg [20:0] k_buf [0:2];
    reg [23:0] e_buf [0:2];
    reg [45:0] den_acc;
    reg [35:0] mp_ll;
    reg [23:0] mp_lh;
    reg [26:0] mp_hl;
    reg [45:0] mp_sum;

    wire [20:0] cur_k = k_buf[ng_path];
    wire [23:0] cur_e = e_buf[ng_path];

    // Restoring binary divider for 2^58 / den:
    // Notice 2^58 = 1 << 58. Since den >= 222641 << 20 > 2^37, quotient < 2^21 (21 bits).
    // Bit index i runs from 20 down to 0 (21 steps):
    //   Start with rem = 1 << (58 - 21) = 1 << 37 (no, 2^58 = (1<<37) << 21!).
    //   Check: after shifting left 1 bit for bit i=20, rem = 1<<38; ...;
    //   at i=0, total weight of initial 1 is 1 << (37 + 21) = 1 << 58!
    //   EXACT! For any dividend D = 1<<58 and divisor den > 2^37, initial rem = 47'd1 << 37 < den!
    //   Wait: what if in a synthetic unit test den <= 2^37? To be 100% general for ANY den >= 1,
    //   let quotient have 22 bits (so overflow >= 2^21 is detected cleanly) and start at bit 21
    //   with rem = 1 << 36 (if den > 1<<36), OR simply run 24 steps from rem = 1<<34!
    //   Wait: min residual in Phase 7C is 222,641 -> den >= 222,641 * 2^20 = 2.33e11 > 2^37.
    //   Starting at bit 22 with initial rem = 47'd1 << 36 (total 36+22=58) handles ANY den > 2^36
    //   (i.e. gain < 2^22 = 4.0) and saturates cleanly to 2^21-1 whenever q >= 2^21!
    reg [4:0]  div_step;
    reg [46:0] div_rem;
    reg [21:0] div_q;

    wire [46:0] rem_shift = {div_rem[45:0], 1'b0};
    wire [47:0] rem_sub = {1'b0, rem_shift} - {2'd0, den_acc};
    wire        rem_ge = !rem_sub[47];
    wire [46:0] rem_next = rem_ge ? rem_sub[46:0] : rem_shift;
    wire [21:0] q_next    = {div_q[20:0], rem_ge};

    // Ties-to-even rounding from registered final (div_q, div_rem) in separate NG_ROUND state.
    wire [47:0] two_rem   = {div_rem, 1'b0};
    wire        round_up  = (two_rem > {2'd0, den_acc}) || ((two_rem == {2'd0, den_acc}) && div_q[0]);
    reg round_up_r;
    reg [22:0] q_rounded;

    always @(posedge clk) begin
        if (rst) begin
            ng_state <= NG_IDLE;
            ng_busy <= 1'b0;
            ng_done <= 1'b0;
            ng_gain <= 21'd0;
            ng_sat  <= 1'b0;
        end else begin
            ng_done <= 1'b0;
            case (ng_state)
            NG_IDLE: begin
                if (ng_start) begin
                    ng_busy  <= 1'b1;
                    den_acc  <= {2'd0, ng_residual, 20'd0};
                    k_buf[0] <= ng_k0; k_buf[1] <= ng_k1; k_buf[2] <= ng_k2;
                    e_buf[0] <= ng_e0; e_buf[1] <= ng_e1; e_buf[2] <= ng_e2;
                    ng_path  <= 2'd0;
                    ng_state <= NG_MUL1;
                end
            end

            NG_MUL1: begin
                mp_ll <= cur_k[17:0]  * cur_e[17:0];
                mp_lh <= cur_k[17:0]  * cur_e[23:18];
                mp_hl <= cur_k[20:18] * cur_e[23:0];
                ng_state <= NG_MUL2;
            end

            NG_MUL2: begin
                mp_sum <= {10'd0, mp_ll} + {4'd0, mp_lh, 18'd0} + {1'b0, mp_hl, 18'd0};
                ng_state <= NG_ACC;
            end

            NG_ACC: begin
                den_acc <= den_acc + mp_sum;
                if (ng_path == 2'd2) begin
                    div_step <= 5'd21; // 22 iterations: 21 down to 0; initial rem = 1 << 36
                    div_rem  <= 47'd1 << 36;
                    div_q    <= 22'd0;
                    ng_state <= NG_DIV;
                end else begin
                    ng_path  <= ng_path + 2'd1;
                    ng_state <= NG_MUL1;
                end
            end

            NG_DIV: begin
                div_rem <= rem_next;
                div_q   <= q_next;
                if (div_step == 5'd0) begin
                    ng_state <= NG_ROUND;
                end else begin
                    div_step <= div_step - 5'd1;
                end
            end

            NG_ROUND: begin
                round_up_r <= round_up;
                ng_state <= NG_ROUND_ADD;
            end

            NG_ROUND_ADD: begin
                q_rounded <= {1'b0, div_q} + {22'd0, round_up_r};
                ng_state <= NG_SAT;
            end

            NG_SAT: begin
                ng_busy <= 1'b0;
                ng_done <= 1'b1;
                if (q_rounded >= 23'd2097152) begin
                    ng_gain <= 21'h1FFFFF;
                    ng_sat  <= 1'b1;
                end else begin
                    ng_gain <= q_rounded[20:0];
                    ng_sat  <= 1'b0;
                end
                ng_state <= NG_IDLE;
            end
            endcase
        end
    end

    // -------------------------------------------------------------------------
    // Part 2: Streaming II=1 cell scorer (power = re^2 + im^2; score = RNE(power*gain, 22)).
    // -------------------------------------------------------------------------
    reg        v1, v2, v3, v4;
    reg [8:0]  r1, r2, r3, r4;
    reg [7:0]  c1, c2, c3, c4;
    reg [20:0] g1, g2;

    // Stage 1: signed 18x18 squares (2 MULT18X18D).
    reg [35:0] re_sq_s1, im_sq_s1;
    // Stage 2: power sum (36-bit unsigned).
    reg [35:0] power_s2;
    // Stage 3: 36x21 unsigned multiply split into 4 small DSP ops (power=18+18, gain=18+3 -> 3 MULT18X18D!).
    reg [35:0] p_ll_s3, p_hl_s3;
    reg [20:0] p_lh_s3, p_hh_s3;
    // Stage 4: exact 57-bit product.
    reg [56:0] prod_s4;

    wire signed [35:0] re_sq_w = $signed(sc_re) * $signed(sc_re);
    wire signed [35:0] im_sq_w = $signed(sc_im) * $signed(sc_im);

    // Exact ties-to-even right shift by 22 on 57-bit unsigned product.
    wire [34:0] q_s4   = prod_s4[56:22];
    wire        rnd_s4 = (prod_s4[21:0] > 22'h200000) || ((prod_s4[21:0] == 22'h200000) && q_s4[0]);

    always @(posedge clk) begin
        if (rst) begin
            v1 <= 1'b0; v2 <= 1'b0; v3 <= 1'b0; v4 <= 1'b0;
            out_valid <= 1'b0;
            out_score <= 35'd0;
        end else begin
            // Stage 1
            v1 <= sc_valid; r1 <= sc_row; c1 <= sc_col; g1 <= sc_gain;
            re_sq_s1 <= re_sq_w;
            im_sq_s1 <= im_sq_w;

            // Stage 2
            v2 <= v1; r2 <= r1; c2 <= c1; g2 <= g1;
            power_s2 <= re_sq_s1 + im_sq_s1;

            // Stage 3: 36x21 unsigned partial products
            v3 <= v2; r3 <= r2; c3 <= c2;
            p_ll_s3 <= power_s2[17:0]  * g2[17:0];
            p_hl_s3 <= power_s2[35:18] * g2[17:0];
            p_lh_s3 <= power_s2[17:0]  * g2[20:18];
            p_hh_s3 <= power_s2[35:18] * g2[20:18];

            // Stage 4: assemble 57-bit product
            v4 <= v3; r4 <= r3; c4 <= c3;
            prod_s4 <= ({21'd0, p_ll_s3} + {3'd0, p_hl_s3, 18'd0})
                     + ({18'd0, p_lh_s3, 18'd0} + {p_hh_s3, 36'd0});

            // Stage 5: round_shift(prod_s4, 22)
            out_valid <= v4;
            out_row   <= r4;
            out_col   <= c4;
            out_score <= q_s4 + {34'd0, rnd_s4};
        end
    end
endmodule
