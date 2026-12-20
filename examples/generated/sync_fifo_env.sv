class sync_fifo_agent extends uvm_agent;
  `uvm_component_utils(sync_fifo_agent)
  uvm_sequencer #(sync_fifo_txn) sqr;
  sync_fifo_driver drv; sync_fifo_monitor mon;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    sqr = uvm_sequencer#(sync_fifo_txn)::type_id::create("sqr", this);
    drv = sync_fifo_driver::type_id::create("drv", this);
    mon = sync_fifo_monitor::type_id::create("mon", this);
  endfunction
  function void connect_phase(uvm_phase phase);
    drv.seq_item_port.connect(sqr.seq_item_export);
  endfunction
endclass

class sync_fifo_env extends uvm_env;
  `uvm_component_utils(sync_fifo_env)
  sync_fifo_agent agent; sync_fifo_scoreboard sb;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    agent = sync_fifo_agent::type_id::create("agent", this);
    sb = sync_fifo_scoreboard::type_id::create("sb", this);
  endfunction
  function void connect_phase(uvm_phase phase);
    agent.mon.ap.connect(sb.imp);
  endfunction
endclass

class sync_fifo_random_seq extends uvm_sequence #(sync_fifo_txn);
  `uvm_object_utils(sync_fifo_random_seq)
  int unsigned n = 500;
  function new(string name="sync_fifo_random_seq"); super.new(name); endfunction
  task body();
    repeat (n) begin
      req = sync_fifo_txn::type_id::create("req");
      start_item(req);
      if (!req.randomize()) `uvm_error("SEQ","randomize failed")
      finish_item(req);
    end
  endtask
endclass

class sync_fifo_test extends uvm_test;
  `uvm_component_utils(sync_fifo_test)
  sync_fifo_env env;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    env = sync_fifo_env::type_id::create("env", this);
  endfunction
  task run_phase(uvm_phase phase);
    sync_fifo_random_seq seq;
    phase.raise_objection(this);
    seq = sync_fifo_random_seq::type_id::create("seq");
    seq.start(env.agent.sqr);
    phase.drop_objection(this);
  endtask
endclass
