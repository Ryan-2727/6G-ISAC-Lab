// Exact 3-stage pipelined signed 36x28 multiplier mapped to 4 ECP5 MULT18X18D DSPs.
// Decomposition:
//   a = a_hi * 2^18 + a[17]*2^17 + a_lo17  (a_hi: 18s, a_lo17: 18s non-negative)
//   b = b_hi * 2^18 + b[17]*2^17 + b_lo17  (b_hi: 10s, b_lo17: 18s non-negative)
//   a*b = (a_hi*b_hi)*2^36 + (a_hi*b_lo17 + b[17]*a_hi*2^17 + a_lo17*b_hi + a[17]*b_hi*2^17)*2^18
//         + (a[17:0]*b[17:0])
// Bit-exact for the entire signed 36-bit x signed 28-bit range (latency = 3 cycles, II = 1).
module mul36x28_pipe(
    input  wire               clk,
    input  wire signed [35:0] a,
    input  wire signed [27:0] b,
    output reg  signed [63:0] p
);
    wire signed [17:0] a_hi   = a[35:18];
    wire signed [17:0] a_lo17 = {1'b0, a[16:0]};
    wire        [17:0] a_lo18 = a[17:0];

    wire signed [9:0]  b_hi   = b[27:18];
    wire signed [17:0] b_lo17 = {1'b0, b[16:0]};
    wire        [17:0] b_lo18 = b[17:0];

    // Stage 1: 4 parallel 18x18 DSP products + 1-bit MSB correction terms.
    reg signed [27:0] p_hh;
    reg signed [35:0] p_hl;
    reg signed [27:0] p_lh;
    reg        [35:0] p_ll;
    reg signed [17:0] corr_hl;
    reg signed [9:0]  corr_lh;

    // Stage 2: balanced middle partial-product summation.
    reg signed [27:0] p_hh_d;
    reg        [35:0] p_ll_d;
    reg signed [37:0] mid_sum;

    wire signed [37:0] p_hl_ext    = {{2{p_hl[35]}}, p_hl};
    wire signed [37:0] corr_hl_ext = {{3{corr_hl[17]}}, corr_hl, 17'd0};
    wire signed [37:0] p_lh_ext    = {{10{p_lh[27]}}, p_lh};
    wire signed [37:0] corr_lh_ext = {{11{corr_lh[9]}}, corr_lh, 17'd0};

    wire signed [45:0] base_hi = {p_hh_d, p_ll_d[35:18]};
    wire signed [45:0] sum_hi  = base_hi + {{8{mid_sum[37]}}, mid_sum};

    always @(posedge clk) begin
        // Stage 1
        p_hh    <= a_hi * b_hi;
        p_hl    <= a_hi * b_lo17;
        p_lh    <= a_lo17 * b_hi;
        p_ll    <= a_lo18 * b_lo18;
        corr_hl <= b[17] ? a_hi : 18'sd0;
        corr_lh <= a[17] ? b_hi : 10'sd0;

        // Stage 2
        p_hh_d  <= p_hh;
        p_ll_d  <= p_ll;
        mid_sum <= (p_hl_ext + corr_hl_ext) + (p_lh_ext + corr_lh_ext);

        // Stage 3
        p       <= {sum_hi, p_ll_d[17:0]};
    end
endmodule
