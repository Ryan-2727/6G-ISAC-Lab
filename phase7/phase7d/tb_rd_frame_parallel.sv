`timescale 1ns/1ps
// Testbench for rd_frame_parallel supporting configurable read latency,
// pseudorandom read/write backpressure stalls, and exact C# word comparison.
module tb_rd_frame_parallel;
    parameter integer LANES = 6;
    reg clk = 0; always #5 clk = ~clk;
    reg rst = 1, start = 0;

    wire               rd_req_valid, wr_req_valid;
    reg                rd_req_ready = 1, wr_req_ready = 1;
    wire        [16:0] rd_req_addr, wr_req_addr;
    reg                rd_rsp_valid = 0;
    reg  signed [35:0] rd_rsp_re = 0, rd_rsp_im = 0;
    wire signed [35:0] wr_req_re, wr_req_im;
    wire               busy, done, overflow, saturation;

    reg [71:0] mem      [0:131071];
    reg [71:0] expected [0:131071];
    reg [1023:0] input_path, output_path;

    integer read_lat = 1, stall_mode = 0, expect_sat = 0, expect_ovf = 0;
    integer cycles = 0, reads = 0, writes = 0, mismatch = 0, k;

    // Configurable read-latency pipeline (1..16 cycles).
    reg        lat_v  [0:15];
    reg [71:0] lat_d  [0:15];
    reg [31:0] lfsr = 32'h20261225;

    rd_frame_parallel #(.LANES(LANES)) dut(
        .clk(clk), .rst(rst), .start(start),
        .rd_req_valid(rd_req_valid), .rd_req_ready(rd_req_ready), .rd_req_addr(rd_req_addr),
        .rd_rsp_valid(rd_rsp_valid), .rd_rsp_re(rd_rsp_re), .rd_rsp_im(rd_rsp_im),
        .wr_req_valid(wr_req_valid), .wr_req_ready(wr_req_ready), .wr_req_addr(wr_req_addr),
        .wr_req_re(wr_req_re), .wr_req_im(wr_req_im),
        .busy(busy), .done(done), .overflow(overflow), .saturation(saturation)
    );

    integer p;
    always @(posedge clk) begin
        if (rst) begin
            for (p = 0; p < 16; p = p + 1) begin lat_v[p] <= 1'b0; lat_d[p] <= 72'd0; end
            rd_rsp_valid <= 1'b0;
            rd_req_ready <= 1'b1;
            wr_req_ready <= 1'b1;
        end else begin
            if (busy) cycles <= cycles + 1;
            lfsr <= {lfsr[30:0], lfsr[31] ^ lfsr[21] ^ lfsr[1] ^ lfsr[0]};
            if (stall_mode != 0) begin
                // ~25% stall rate on read and write channels independently.
                rd_req_ready <= (lfsr[1:0] != 2'b00);
                wr_req_ready <= (lfsr[3:2] != 2'b00);
            end else begin
                rd_req_ready <= 1'b1;
                wr_req_ready <= 1'b1;
            end

            // Write port updates external RAM.
            if (wr_req_valid && wr_req_ready) begin
                mem[wr_req_addr] <= {wr_req_re, wr_req_im};
                writes <= writes + 1;
            end

            // Shift read-latency pipeline.
            for (p = 15; p > 0; p = p - 1) begin
                lat_v[p] <= lat_v[p-1];
                lat_d[p] <= lat_d[p-1];
            end
            if (rd_req_valid && rd_req_ready) begin
                lat_v[0] <= 1'b1;
                lat_d[0] <= mem[rd_req_addr];
                reads <= reads + 1;
            end else begin
                lat_v[0] <= 1'b0;
                lat_d[0] <= 72'd0;
            end

            // Tap read response at configured latency (read_lat=1 -> direct next-cycle from lat_v[0]).
            if (read_lat <= 1) begin
                if (rd_req_valid && rd_req_ready) begin
                    rd_rsp_valid <= 1'b1;
                    {rd_rsp_re, rd_rsp_im} <= mem[rd_req_addr];
                end else begin
                    rd_rsp_valid <= 1'b0;
                end
            end else begin
                rd_rsp_valid <= lat_v[read_lat - 2];
                {rd_rsp_re, rd_rsp_im} <= lat_d[read_lat - 2];
            end
        end
    end

    initial begin
        if (!$value$plusargs("input=%s", input_path) || !$value$plusargs("output=%s", output_path))
            $fatal(1, "missing fixture paths");
        if ($value$plusargs("read_lat=%d", read_lat)) ;
        if ($value$plusargs("stall=%d", stall_mode)) ;
        if ($value$plusargs("expect_sat=%d", expect_sat)) ;
        if ($value$plusargs("expect_ovf=%d", expect_ovf)) ;

        $readmemh(input_path, mem);
        $readmemh(output_path, expected);
        repeat (4) @(negedge clk);
        rst = 0;
        start = 1;
        @(negedge clk);
        start = 0;
        wait (done);
        @(negedge clk);

        for (k = 0; k < 131072; k = k + 1) begin
            if (mem[k] !== expected[k]) begin
                if (mismatch < 8)
                    $display("mismatch cell=%d actual=%h expected=%h", k, mem[k], expected[k]);
                mismatch = mismatch + 1;
            end
        end
        $display("RD_FRAME_PARALLEL lanes=%0d lat=%0d stall=%0d cycles=%0d reads=%0d writes=%0d mismatches=%0d overflow=%0d saturation=%0d",
                 LANES, read_lat, stall_mode, cycles, reads, writes, mismatch, overflow, saturation);
        if (mismatch != 0 || reads != 262144 || writes != 262144 || overflow != expect_ovf || saturation != expect_sat)
            $fatal(1, "RD parallel frame verification failed");
        $finish;
    end

    initial begin #120000000; $fatal(1, "parallel frame timeout"); end
endmodule
