"""SystemVerilog templates for generated UVM files.
Kept separate from generator logic so editing generated code
style does not touch the main flow."""
from string import Template

from spec import Signal

def _decl(s: Signal) -> str:
    return f"  logic [{s.width-1}:0] {s.name};" if s.width > 1 else f"  logic {s.name};"

T_IF = Template("""interface ${dut}_if(input logic ${clock});
  logic ${reset};
${decls}
endinterface
""")
T_TXN = Template("""class ${dut}_txn extends uvm_sequence_item;
${fields}
  constraint c_default { /* TODO: add protocol constraints */ }
  `uvm_object_utils(${dut}_txn)
  function new(string name="${dut}_txn"); super.new(name); endfunction
endclass
""")
T_DRIVER = Template("""class ${dut}_driver extends uvm_driver #(${dut}_txn);
  `uvm_component_utils(${dut}_driver)
  virtual ${dut}_if vif;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual ${dut}_if)::get(this,"","vif",vif))
      `uvm_fatal("NOVIF","${dut}_if not set")
  endfunction
  task run_phase(uvm_phase phase);
    forever begin
      seq_item_port.get_next_item(req);
      @(posedge vif.${clock});
${drive}
      seq_item_port.item_done();
    end
  endtask
endclass
""")
T_MONITOR = Template("""class ${dut}_monitor extends uvm_monitor;
  `uvm_component_utils(${dut}_monitor)
  virtual ${dut}_if vif;
  uvm_analysis_port #(${dut}_txn) ap;
  function new(string name, uvm_component parent);
    super.new(name,parent); ap = new("ap", this);
  endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual ${dut}_if)::get(this,"","vif",vif))
      `uvm_fatal("NOVIF","${dut}_if not set")
  endfunction
  task run_phase(uvm_phase phase);
    ${dut}_txn t;
    forever begin
      @(posedge vif.${clock});
      t = ${dut}_txn::type_id::create("t");
${sample}
      ap.write(t);
    end
  endtask
endclass
""")
T_SB = Template("""class ${dut}_scoreboard extends uvm_scoreboard;
  `uvm_component_utils(${dut}_scoreboard)
  uvm_analysis_imp #(${dut}_txn, ${dut}_scoreboard) imp;
  int unsigned checks, errors;
  covergroup cg_${dut} with function sample(${dut}_txn t);
${coverpoints}
  endgroup
  function new(string name, uvm_component parent);
    super.new(name,parent); imp = new("imp", this); cg_${dut} = new();
  endfunction
  function void write(${dut}_txn t);
    cg_${dut}.sample(t);
    checks++;
    // TODO: reference-model prediction + comparison
  endfunction
  function void report_phase(uvm_phase phase);
    `uvm_info("SB", $$sformatf("checks=%0d errors=%0d coverage=%.1f%%",
              checks, errors, cg_${dut}.get_coverage()), UVM_LOW)
  endfunction
endclass
""")
T_ENV = Template("""class ${dut}_agent extends uvm_agent;
  `uvm_component_utils(${dut}_agent)
  uvm_sequencer #(${dut}_txn) sqr;
  ${dut}_driver drv; ${dut}_monitor mon;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    sqr = uvm_sequencer#(${dut}_txn)::type_id::create("sqr", this);
    drv = ${dut}_driver::type_id::create("drv", this);
    mon = ${dut}_monitor::type_id::create("mon", this);
  endfunction
  function void connect_phase(uvm_phase phase);
    drv.seq_item_port.connect(sqr.seq_item_export);
  endfunction
endclass

class ${dut}_env extends uvm_env;
  `uvm_component_utils(${dut}_env)
  ${dut}_agent agent; ${dut}_scoreboard sb;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    agent = ${dut}_agent::type_id::create("agent", this);
    sb = ${dut}_scoreboard::type_id::create("sb", this);
  endfunction
  function void connect_phase(uvm_phase phase);
    agent.mon.ap.connect(sb.imp);
  endfunction
endclass

class ${dut}_random_seq extends uvm_sequence #(${dut}_txn);
  `uvm_object_utils(${dut}_random_seq)
  int unsigned n = ${num_txns};
  function new(string name="${dut}_random_seq"); super.new(name); endfunction
  task body();
    repeat (n) begin
      req = ${dut}_txn::type_id::create("req");
      start_item(req);
      if (!req.randomize()) `uvm_error("SEQ","randomize failed")
      finish_item(req);
    end
  endtask
endclass

class ${dut}_test extends uvm_test;
  `uvm_component_utils(${dut}_test)
  ${dut}_env env;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    env = ${dut}_env::type_id::create("env", this);
  endfunction
  task run_phase(uvm_phase phase);
    ${dut}_random_seq seq;
    phase.raise_objection(this);
    seq = ${dut}_random_seq::type_id::create("seq");
    seq.start(env.agent.sqr);
    phase.drop_objection(this);
  endtask
endclass
""")
T_TOP = Template("""module tb_top;
  import uvm_pkg::*;
  logic ${clock} = 0;
  always #5 ${clock} = ~${clock};
  ${dut}_if vif(${clock});
  ${dut} dut (.${clock}(${clock}), .${reset}(vif.${reset})${conns});
  initial begin
    vif.${reset} = 0;
    uvm_config_db#(virtual ${dut}_if)::set(null, "*", "vif", vif);
    #23 vif.${reset} = 1;
    run_test("${dut}_test");
  end
endmodule
""")
