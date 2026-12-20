interface sync_fifo_if(input logic clk);
  logic rst_n;
  logic wr_en;
  logic rd_en;
  logic [31:0] wr_data;
  logic [31:0] rd_data;
  logic full;
  logic empty;
endinterface
