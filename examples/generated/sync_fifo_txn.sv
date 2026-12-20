class sync_fifo_txn extends uvm_sequence_item;
  rand bit wr_en;
  rand bit rd_en;
  rand bit [31:0] wr_data;
  bit [31:0] rd_data;
  bit full;
  bit empty;
  constraint c_default { /* TODO: add protocol constraints */ }
  `uvm_object_utils(sync_fifo_txn)
  function new(string name="sync_fifo_txn"); super.new(name); endfunction
endclass
