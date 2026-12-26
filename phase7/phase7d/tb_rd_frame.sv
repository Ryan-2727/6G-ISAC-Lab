`timescale 1ns/1ps
module tb_rd_frame;
    reg clk=0; always #5 clk=~clk;
    reg rst=1, start=0;
    wire req_valid, req_write, busy, done, overflow, saturation;
    reg req_ready=1, rsp_valid=0;
    wire [16:0] req_addr;
    wire signed [35:0] req_re, req_im;
    reg signed [35:0] rsp_re, rsp_im;
    reg [71:0] mem[0:131071], expected[0:131071];
    reg [1023:0] input_path, output_path;
    integer cycles=0, reads=0, writes=0, mismatch=0, k;
    rd_frame dut(clk,rst,start,req_valid,req_write,req_ready,req_addr,req_re,req_im,
                 rsp_valid,rsp_re,rsp_im,busy,done,overflow,saturation);
    always @(posedge clk) begin
        if (busy) cycles<=cycles+1;
        rsp_valid<=0;
        if(req_valid && req_ready) begin
            if(req_write) begin mem[req_addr]<={req_re,req_im}; writes<=writes+1; end
            else begin {rsp_re,rsp_im}<=mem[req_addr]; rsp_valid<=1; reads<=reads+1; end
        end
    end
    initial begin
        if (!$value$plusargs("input=%s",input_path) || !$value$plusargs("output=%s",output_path)) $fatal(1,"missing fixture paths");
        $readmemh(input_path,mem); $readmemh(output_path,expected);
        repeat(3) @(negedge clk); rst=0; start=1;
        @(negedge clk); start=0;
        wait(done); @(negedge clk);
        for(k=0;k<131072;k=k+1) if(mem[k]!==expected[k]) begin
            if(mismatch<8) $display("mismatch cell=%d actual=%h expected=%h",k,mem[k],expected[k]);
            mismatch=mismatch+1;
        end
        $display("RD_FRAME cycles=%d reads=%d writes=%d mismatches=%d overflow=%d saturation=%d",cycles,reads,writes,mismatch,overflow,saturation);
        if(mismatch || overflow || saturation || reads!=262144 || writes!=262144) $fatal(1,"RD frame failed");
        $finish;
    end
    initial begin #120000000; $fatal(1,"frame timeout"); end
endmodule
