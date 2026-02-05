`timescale 1ns/1ps
// 8-bit AXI Stream multiplier — 2-cycle latency, unsigned product on M_AXIS.
// Ready when idle or when result has been accepted by master (s_axis_tready).
module axi_stream_multiplier (
    input  wire        clk,
    input  wire        rst_n,
    // S_AXIS: Slave AXI Stream (inputs a[7:0], b[15:8])
    input  wire        s_axis_tvalid,
    output wire        s_axis_tready,
    input  wire [15:0] s_axis_tdata,
    // M_AXIS: Master AXI Stream (output: 16-bit product)
    output reg         m_axis_tvalid,
    input  wire        m_axis_tready,
    output reg  [15:0] m_axis_tdata
);
    wire [7:0] a_in = s_axis_tdata[7:0];
    wire [7:0] b_in = s_axis_tdata[15:8];
    wire       accept = s_axis_tvalid & s_axis_tready;

    reg [1:0]  busy_cnt;
    reg [15:0] pipe_0, pipe_1;

    // Ready when idle or when we've finished presenting (result accepted by master)
    assign s_axis_tready = (busy_cnt == 2'd0) && (!m_axis_tvalid || m_axis_tready);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            busy_cnt      <= 2'd0;
            pipe_0        <= 16'd0;
            pipe_1        <= 16'd0;
            m_axis_tvalid <= 1'b0;
            m_axis_tdata  <= 16'd0;
        end else begin
            if (accept)
                busy_cnt <= 2'd2;
            else if (busy_cnt != 2'd0)
                busy_cnt <= busy_cnt - 1'b1;

            if (accept)
                pipe_0 <= a_in * b_in;

            pipe_1 <= pipe_0;

            if (busy_cnt == 2'd1) begin
                m_axis_tvalid <= 1'b1;
                m_axis_tdata  <= pipe_1;
            end else if (m_axis_tvalid & m_axis_tready) begin
                m_axis_tvalid <= 1'b0;
            end
        end
    end

`ifdef COCOTB_SIM
    initial begin
        $dumpfile("sim_build/dump.vcd");
        $dumpvars(0, axi_stream_multiplier);
    end
`endif
endmodule
