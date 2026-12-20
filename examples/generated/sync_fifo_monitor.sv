class sync_fifo_monitor extends uvm_monitor;
  `uvm_component_utils(sync_fifo_monitor)
  virtual sync_fifo_if vif;
  uvm_analysis_port #(sync_fifo_txn) ap;
  function new(string name, uvm_component parent);
    super.new(name,parent); ap = new("ap", this);
  endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual sync_fifo_if)::get(this,"","vif",vif))
      `uvm_fatal("NOVIF","sync_fifo_if not set")
  endfunction
  task run_phase(uvm_phase phase);
    sync_fifo_txn t;
    forever begin
      @(posedge vif.clk);
      t = sync_fifo_txn::type_id::create("t");
      t.wr_en = vif.wr_en;
      t.rd_en = vif.rd_en;
      t.wr_data = vif.wr_data;
      t.rd_data = vif.rd_data;
      t.full = vif.full;
      t.empty = vif.empty;
      ap.write(t);
    end
  endtask
endclass
