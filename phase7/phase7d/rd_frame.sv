// External scratch RAM contains one matched frame (row-major, complex M=256).
// Read requests have a response-valid handshake; writes are accepted with req_ready.
module rd_frame(
    input wire clk, rst, start,
    output wire req_valid, req_write, input wire req_ready,
    output wire [16:0] req_addr,
    output wire signed [35:0] req_re, req_im,
    input wire rsp_valid, input wire signed [35:0] rsp_re, rsp_im,
    output reg busy, done, overflow, saturation
);
    localparam IDLE=0, BEGIN_VECTOR=1, REQUEST=2, RESPONSE=3, WRITE=4, WAIT_FFT=5;
    (* fsm_encoding="none" *) reg [2:0] state;
    reg axis;
    reg [8:0] vector_index, sample_index;
    wire fft_ready, fft_valid, fft_done, fft_overflow;
    wire signed [35:0] fft_re, fft_im;
    wire [8:0] fft_index;
    wire final_sample=sample_index==(axis ? 9'd255:9'd511);
    wire final_output=fft_index==(axis ? 9'd255:9'd511);
    wire [7:0] shifted=fft_index[7:0]^8'h80;
    wire signed [35:0] input_re=axis ? rsp_re : rsp_re<<<3;
    wire signed [35:0] input_im=axis ? rsp_im : rsp_im<<<3;
    function automatic signed [35:0] round8(input signed [35:0] x);
        reg signed [35:0] q;
        begin q=x>>>8; round8=q+((x[7:0]>8'h80)||((x[7:0]==8'h80)&&q[0])); end
    endfunction
    function automatic signed [35:0] clip18(input signed [35:0] x);
        clip18=x>131071 ? 36'sd131071 : x< -131072 ? -36'sd131072 : x;
    endfunction
    wire signed [35:0] rounded_re=round8(fft_re), rounded_im=round8(fft_im);
    assign req_valid=state==REQUEST || (state==WRITE && fft_valid);
    assign req_write=state==WRITE;
    assign req_addr=axis ? {vector_index, (req_write ? shifted : sample_index[7:0])}
                         : {(req_write ? fft_index : sample_index), vector_index[7:0]};
    assign req_re=axis ? clip18(rounded_re) : fft_re;
    assign req_im=axis ? clip18(rounded_im) : fft_im;
    fft_vector core(clk,rst,state==BEGIN_VECTOR,!axis,!axis,1'b1,
        state==RESPONSE && rsp_valid,input_re,input_im,fft_ready,
        fft_valid,state==WRITE && req_ready,fft_re,fft_im,fft_index,fft_done,fft_overflow);
    always @(posedge clk) begin
        if(rst) begin state<=IDLE; busy<=0; done<=0; overflow<=0; saturation<=0; end
        else begin
            done<=0;
            case(state)
            IDLE: if(start) begin axis<=0; vector_index<=0; busy<=1; overflow<=0; saturation<=0; state<=BEGIN_VECTOR; end
            BEGIN_VECTOR: begin sample_index<=0; state<=REQUEST; end
            REQUEST: if(req_ready) state<=RESPONSE;
            RESPONSE: if(rsp_valid && fft_ready) begin
                if(final_sample) state<=WRITE;
                else begin sample_index<=sample_index+1'b1; state<=REQUEST; end
            end
            WRITE: if(fft_valid && req_ready) begin
                if(axis && (rounded_re!=req_re || rounded_im!=req_im)) saturation<=1;
                if(final_output) state<=WAIT_FFT;
            end
            WAIT_FFT: if(fft_done) begin
                if(fft_overflow) overflow<=1;
                if(vector_index==(axis ? 9'd511:9'd255)) begin
                    if(axis) begin state<=IDLE; busy<=0; done<=1; end
                    else begin axis<=1; vector_index<=0; state<=BEGIN_VECTOR; end
                end else begin vector_index<=vector_index+1'b1; state<=BEGIN_VECTOR; end
            end
            default: state<=IDLE;
            endcase
        end
    end
endmodule
