module tb_top;
  import uvm_pkg::*;
  logic clk = 0;
  always #5 clk = ~clk;
  sync_fifo_if vif(clk);
  sync_fifo dut (.clk(clk), .rst_n(vif.rst_n), .wr_en(vif.wr_en), .rd_en(vif.rd_en), .wr_data(vif.wr_data), .rd_data(vif.rd_data), .full(vif.full), .empty(vif.empty));
  initial begin
    vif.rst_n = 0;
    uvm_config_db#(virtual sync_fifo_if)::set(null, "*", "vif", vif);
    #23 vif.rst_n = 1;
    run_test("sync_fifo_test");
  end
endmodule
