class sync_fifo_driver extends uvm_driver #(sync_fifo_txn);
  `uvm_component_utils(sync_fifo_driver)
  virtual sync_fifo_if vif;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual sync_fifo_if)::get(this,"","vif",vif))
      `uvm_fatal("NOVIF","sync_fifo_if not set")
  endfunction
  task run_phase(uvm_phase phase);
    forever begin
      seq_item_port.get_next_item(req);
      @(posedge vif.clk);
      vif.wr_en <= req.wr_en;
      vif.rd_en <= req.rd_en;
      vif.wr_data <= req.wr_data;
      seq_item_port.item_done();
    end
  endtask
endclass
