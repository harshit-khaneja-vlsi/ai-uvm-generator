class sync_fifo_scoreboard extends uvm_scoreboard;
  `uvm_component_utils(sync_fifo_scoreboard)
  uvm_analysis_imp #(sync_fifo_txn, sync_fifo_scoreboard) imp;
  int unsigned checks, errors;
  covergroup cg_sync_fifo with function sample(sync_fifo_txn t);
    cp_wr_en: coverpoint t.wr_en;
    cp_rd_en: coverpoint t.rd_en;
    cp_wr_data: coverpoint t.wr_data;
  endgroup
  function new(string name, uvm_component parent);
    super.new(name,parent); imp = new("imp", this); cg_sync_fifo = new();
  endfunction
  function void write(sync_fifo_txn t);
    cg_sync_fifo.sample(t);
    checks++;
    // TODO: reference-model prediction + comparison
  endfunction
  function void report_phase(uvm_phase phase);
    `uvm_info("SB", $sformatf("checks=%0d errors=%0d coverage=%.1f%%",
              checks, errors, cg_sync_fifo.get_coverage()), UVM_LOW)
  endfunction
endclass
