// Phase 7D exact 3-path 2-pass coordinate-search registration (144-bit cross-product comparator).
// Bit-for-bit identical to Phase 7C bittrue_kernel.cs Fit():
//   min_prof[x] = min(profile[2*x], profile[2*x+1]), x = 0..11 (signed 20-bit F12)
//   c_x = tpl0[i,x] + tpl1[j,x] + tpl2[l,x] (signed 22-bit F14)
//   d = sum_x c_x * min_prof[x] (signed 46-bit), norm = sum_x c_x^2 (unsigned 48-bit)
//   Comparison maximizes d / sqrt(norm) via sign check + exact unsigned 144-bit |d|^2*bn vs |bd|^2*norm.
module path_registration(
    input  wire               clk, rst, seq_reset, start, frame_zero,
    // Read port to 24-entry causal profile EMA table (signed 20-bit F12).
    output reg         [4:0]  prof_addr,
    input  wire signed [19:0] prof_data,
    output reg                busy, done,
    output reg         [6:0]  h0, h1, h2
);
    localparam [4:0]
        ST_IDLE     = 4'd0,
        ST_MIN_REQ0 = 4'd1,
        ST_MIN_RD0  = 4'd2,
        ST_MIN_RD1  = 4'd3,
        ST_MIN_CMP  = 4'd4,
        ST_CAND_ST  = 4'd5,
        ST_ACC_RD   = 4'd6,
        ST_ACC_SUM  = 4'd7,
        ST_ACC_MUL  = 4'd8,
        ST_ACC_ADD  = 4'd9,
        ST_DECIDE   = 4'd10,
        ST_SQ_MUL   = 4'd11,
        ST_SQ_ADD   = 4'd12,
        ST_M3_MUL   = 4'd13,
        ST_M3_ADD   = 4'd14,
        ST_CMP144   = 4'd15,
        ST_CMP_DEC  = 5'd16;

    (* fsm_encoding="none" *) reg [4:0] state;

    // 3 separate template ROMs (each 81*12 = 972 entries of signed 20-bit F14).
    reg signed [19:0] tpl0 [0:1023];
    reg signed [19:0] tpl1 [0:1023];
    reg signed [19:0] tpl2 [0:1023];
    initial begin
        $readmemh("tpl0_q14.hex", tpl0);
        $readmemh("tpl1_q14.hex", tpl1);
        $readmemh("tpl2_q14.hex", tpl2);
    end

    reg signed [19:0] min_prof [0:11];
    reg signed [19:0] p_even_r;

    reg        pass_idx;
    reg [1:0]  path_idx;
    reg [6:0]  cand_k, best_k;
    reg [3:0]  row_x;
    reg [6:0]  prev_h [0:2];

    wire [6:0] ci = (path_idx == 2'd0) ? cand_k : prev_h[0];
    wire [6:0] cj = (path_idx == 2'd1) ? cand_k : prev_h[1];
    wire [6:0] cl = (path_idx == 2'd2) ? cand_k : prev_h[2];

    wire [9:0] addr0 = ({3'd0, ci} << 3) + ({3'd0, ci} << 2) + {6'd0, row_x};
    wire [9:0] addr1 = ({3'd0, cj} << 3) + ({3'd0, cj} << 2) + {6'd0, row_x};
    wire [9:0] addr2 = ({3'd0, cl} << 3) + ({3'd0, cl} << 2) + {6'd0, row_x};

    // Registered ROM outputs -> sum -> pipelined products -> accumulate.
    reg signed [19:0] t0_r, t1_r, t2_r, mp_r;
    reg signed [21:0] cx_r;
    reg signed [19:0] mp_d;

    // Split signed 22-bit cx = cx_hi(5s)*2^17 + cx_lo(17u) and signed 20-bit mp = mp_hi(3s)*2^17 + mp_lo(17u).
    wire signed [4:0]  cx_hi = cx_r[21:17];
    wire signed [17:0] cx_lo = {1'b0, cx_r[16:0]};
    wire signed [2:0]  mp_hi = mp_d[19:17];
    wire signed [17:0] mp_lo = {1'b0, mp_d[16:0]};

    reg signed [35:0] dot_ll, norm_ll;
    reg signed [23:0] dot_hl, dot_lh, norm_hl;
    reg signed [9:0]  dot_hh, norm_hh;

    reg signed [45:0] d_acc, best_d;
    reg        [47:0] n_acc, best_n;

    wire signed [45:0] dot_term = {{10{dot_ll[35]}}, dot_ll}
                                + ({{5{dot_hl[23]}}, dot_hl, 17'd0} + {{5{dot_lh[23]}}, dot_lh, 17'd0})
                                + {{2{dot_hh[9]}}, dot_hh, 34'd0};
    wire signed [47:0] norm_term = {{12{norm_ll[35]}}, norm_ll}
                                 + {{6{norm_hl[23]}}, norm_hl, 18'd0} // 2 * cx_hi * cx_lo << 17
                                 + {{4{norm_hh[9]}}, norm_hh, 34'd0};

    // Iterative exact 144-bit unsigned Mul3: computes A = |d|^2*best_n then B = |best_d|^2*n_acc
    // using a single 16x16 unsigned multiplier (1 MULT18X18D).
    reg        cmp_phase; // 0: computing A, 1: computing B
    reg [47:0] op_d, op_n;
    reg [95:0] sq_acc;
    reg [143:0] prod_acc, prod_a;
    reg [2:0]  limb_a;
    reg [1:0]  limb_b;
    reg [31:0] limb_p;
    reg [3:0]  limb_shift; // shift in units of 16 bits (0..7)

    function automatic [15:0] get_limb48(input [47:0] v, input [1:0] idx);
        case (idx)
            2'd0: get_limb48 = v[15:0];
            2'd1: get_limb48 = v[31:16];
            default: get_limb48 = v[47:32];
        endcase
    endfunction

    function automatic [15:0] get_limb96(input [95:0] v, input [2:0] idx);
        case (idx)
            3'd0: get_limb96 = v[15:0];
            3'd1: get_limb96 = v[31:16];
            3'd2: get_limb96 = v[47:32];
            3'd3: get_limb96 = v[63:48];
            3'd4: get_limb96 = v[79:64];
            default: get_limb96 = v[95:80];
        endcase
    endfunction

    wire [47:0] mag_d  = d_acc[45]  ? {2'd0, -d_acc}  : {2'd0, d_acc};
    wire [47:0] mag_bd = best_d[45] ? {2'd0, -best_d} : {2'd0, best_d};

    wire [95:0]  sq_shifted   = ({64'd0, limb_p}) << ({limb_shift[2:0], 4'd0});
    wire [143:0] prod_shifted = ({112'd0, limb_p}) << ({limb_shift, 4'd0});

    // Split 144-bit comparison (A vs B) into three 48-bit comparisons for high Fmax.
    reg a_hi_gt;
    wire next_hi_gt = (prod_a[143:96] > prod_acc[143:96]);
    reg a_hi_eq;
    wire next_hi_eq = (prod_a[143:96] == prod_acc[143:96]);
    reg a_md_gt;
    wire next_md_gt = (prod_a[95:48]  > prod_acc[95:48]);
    reg a_md_eq;
    wire next_md_eq = (prod_a[95:48]  == prod_acc[95:48]);
    reg a_lo_gt;
    wire next_lo_gt = (prod_a[47:0]   > prod_acc[47:0]);
    reg a_lo_eq;
    wire next_lo_eq = (prod_a[47:0]   == prod_acc[47:0]);
    wire a_gt_b  = a_hi_gt || (a_hi_eq && (a_md_gt || (a_md_eq && a_lo_gt)));
    wire a_lt_b  = !a_gt_b && !(a_hi_eq && a_md_eq && a_lo_eq);

    task automatic advance_candidate(input [6:0] winner_k);
        begin
            if (cand_k == 7'd80) begin
                prev_h[path_idx] <= winner_k;
                cand_k <= 7'd0;
                if (path_idx == 2'd2) begin
                    path_idx <= 2'd0;
                    if (pass_idx == 1'b1) begin
                        h0 <= prev_h[0];
                        h1 <= prev_h[1];
                        h2 <= winner_k; // path_idx == 2 just updated
                        busy <= 1'b0;
                        done <= 1'b1;
                        state <= ST_IDLE;
                    end else begin
                        pass_idx <= 1'b1;
                        state <= ST_CAND_ST;
                    end
                end else begin
                    path_idx <= path_idx + 2'd1;
                    state <= ST_CAND_ST;
                end
            end else begin
                cand_k <= cand_k + 7'd1;
                state <= ST_CAND_ST;
            end
        end
    endtask

    always @(posedge clk) begin
        if (rst || seq_reset) begin
            state <= ST_IDLE;
            busy <= 1'b0;
            done <= 1'b0;
            prof_addr <= 5'd0;
            prev_h[0] <= 7'd40; prev_h[1] <= 7'd40; prev_h[2] <= 7'd40;
            h0 <= 7'd40; h1 <= 7'd40; h2 <= 7'd40;
        end else begin
            done <= 1'b0;
            case (state)
            ST_IDLE: begin
                if (start) begin
                    if (frame_zero) begin
                        h0 <= prev_h[0]; h1 <= prev_h[1]; h2 <= prev_h[2];
                        done <= 1'b1;
                    end else begin
                        busy <= 1'b1;
                        row_x <= 4'd0;
                        prof_addr <= 5'd0;
                        state <= ST_MIN_REQ0;
                    end
                end
            end

            ST_MIN_REQ0: begin
                // Wait 1 cycle for synchronous prof_data of profile[2*row_x].
                state <= ST_MIN_RD0;
            end

            ST_MIN_RD0: begin
                // prof_data now holds profile[2*row_x]; request 2*row_x+1.
                p_even_r <= prof_data;
                prof_addr <= {row_x, 1'b1};
                state <= ST_MIN_RD1;
            end

            ST_MIN_RD1: begin
                // Wait 1 cycle for synchronous prof_data of profile[2*row_x+1].
                state <= ST_MIN_CMP;
            end

            ST_MIN_CMP: begin
                min_prof[row_x] <= (prof_data < p_even_r) ? prof_data : p_even_r;
                if (row_x == 4'd11) begin
                    pass_idx <= 1'b0;
                    path_idx <= 2'd0;
                    cand_k   <= 7'd0;
                    state    <= ST_CAND_ST;
                end else begin
                    row_x <= row_x + 4'd1;
                    prof_addr <= {row_x + 4'd1, 1'b0};
                    state <= ST_MIN_REQ0;
                end
            end

            ST_CAND_ST: begin
                row_x <= 4'd0;
                d_acc <= 46'sd0;
                n_acc <= 48'd0;
                state <= ST_ACC_RD;
            end

            ST_ACC_RD: begin
                t0_r <= tpl0[addr0];
                t1_r <= tpl1[addr1];
                t2_r <= tpl2[addr2];
                mp_r <= min_prof[row_x];
                state <= ST_ACC_SUM;
            end

            ST_ACC_SUM: begin
                cx_r <= {{2{t0_r[19]}}, t0_r} + {{2{t1_r[19]}}, t1_r} + {{2{t2_r[19]}}, t2_r};
                mp_d <= mp_r;
                state <= ST_ACC_MUL;
            end

            ST_ACC_MUL: begin
                dot_ll  <= cx_lo * mp_lo;
                dot_hl  <= cx_hi * mp_lo;
                dot_lh  <= mp_hi * cx_lo;
                dot_hh  <= cx_hi * mp_hi;
                norm_ll <= cx_lo * cx_lo;
                norm_hl <= cx_hi * cx_lo;
                norm_hh <= cx_hi * cx_hi;
                state   <= ST_ACC_ADD;
            end

            ST_ACC_ADD: begin
                d_acc <= d_acc + dot_term;
                n_acc <= n_acc + norm_term[47:0];
                if (row_x == 4'd11) begin
                    state <= ST_DECIDE;
                end else begin
                    row_x <= row_x + 4'd1;
                    state <= ST_ACC_RD;
                end
            end

            ST_DECIDE: begin
                if (cand_k == 7'd0) begin
                    best_k <= 7'd0; best_d <= d_acc; best_n <= n_acc;
                    advance_candidate(7'd0);
                end else if (!d_acc[45] && best_d[45]) begin
                    best_k <= cand_k; best_d <= d_acc; best_n <= n_acc;
                    advance_candidate(cand_k);
                end else if (d_acc[45] && !best_d[45]) begin
                    advance_candidate(best_k);
                end else begin
                    cmp_phase <= 1'b0;
                    op_d <= mag_d;
                    op_n <= best_n;
                    sq_acc <= 96'd0;
                    limb_a <= 3'd0;
                    limb_b <= 2'd0;
                    state  <= ST_SQ_MUL;
                end
            end

            ST_SQ_MUL: begin
                limb_p <= get_limb48(op_d, limb_a[1:0]) * get_limb48(op_d, limb_b);
                limb_shift <= {1'b0, limb_a} + {2'd0, limb_b};
                state <= ST_SQ_ADD;
            end

            ST_SQ_ADD: begin
                sq_acc <= sq_acc + sq_shifted;
                if (limb_b == 2'd2) begin
                    limb_b <= 2'd0;
                    if (limb_a == 3'd2) begin
                        limb_a <= 3'd0;
                        prod_acc <= 144'd0;
                        state <= ST_M3_MUL;
                    end else begin
                        limb_a <= limb_a + 3'd1;
                        state <= ST_SQ_MUL;
                    end
                end else begin
                    limb_b <= limb_b + 2'd1;
                    state <= ST_SQ_MUL;
                end
            end

            ST_M3_MUL: begin
                limb_p <= get_limb96(sq_acc, limb_a) * get_limb48(op_n, limb_b);
                limb_shift <= {1'b0, limb_a} + {2'd0, limb_b};
                state <= ST_M3_ADD;
            end

            ST_M3_ADD: begin
                prod_acc <= prod_acc + prod_shifted;
                if (limb_b == 2'd2) begin
                    limb_b <= 2'd0;
                    if (limb_a == 3'd5) begin
                        if (!cmp_phase) begin
                            prod_a <= prod_acc + prod_shifted;
                            cmp_phase <= 1'b1;
                            op_d <= mag_bd;
                            op_n <= n_acc;
                            sq_acc <= 96'd0;
                            limb_a <= 3'd0;
                            limb_b <= 2'd0;
                            state <= ST_SQ_MUL;
                        end else begin
                            state <= ST_CMP144;
                        end
                    end else begin
                        limb_a <= limb_a + 3'd1;
                        state <= ST_M3_MUL;
                    end
                end else begin
                    limb_b <= limb_b + 2'd1;
                    state <= ST_M3_MUL;
                end
            end

            ST_CMP144: begin
                a_hi_gt <= next_hi_gt;
                a_hi_eq <= next_hi_eq;
                a_md_gt <= next_md_gt;
                a_md_eq <= next_md_eq;
                a_lo_gt <= next_lo_gt;
                a_lo_eq <= next_lo_eq;
                state <= ST_CMP_DEC;
            end

            ST_CMP_DEC: begin
                if ((!d_acc[45] && a_gt_b) || (d_acc[45] && a_lt_b)) begin
                    best_k <= cand_k;
                    best_d <= d_acc;
                    best_n <= n_acc;
                    advance_candidate(cand_k);
                end else begin
                    advance_candidate(best_k);
                end
            end

            default: state <= ST_IDLE;
            endcase
        end
    end
endmodule
