# UVM Testbench Generator

Small Python tool. Give it a JSON spec of a DUT (name, clock,
reset, signals), it generates basic UVM files: interface,
transaction, driver, monitor, scoreboard, env, test, tb_top.

I made this because writing same UVM boilerplate again and again
was taking lot of time. Generated code is a starting skeleton,
protocol specific parts still need manual work.

## How I divided it

| File | What it does |
|---|---|
| `src/uvm_gen.py` | top file / CLI, joins everything |
| `src/spec.py` | Signal and Spec classes, input checking |
| `src/templates.py` | SystemVerilog templates |
| `src/generator.py` | generate() + coverage feedback helper |
| `examples/sync_fifo_spec.json` | example DUT spec (sync FIFO) |
| `examples/generated/` | generated output for that spec, 8 files |
| `tests/test_uvm_gen.py` | unit tests (`make test`) |

```
 spec.json --> spec.py (check input) --> generator.py
                                            |
                                     templates.py
                                            |
                                            v
                              generated .sv files
```

Only Python standard library is used, no extra packages.
Coverage feedback part reads a `{bin: hits}` report and lists
bins which are not hit yet, so next sequence can target them.

## Run

    make test    # unit tests
    make gen     # generate for examples/sync_fifo_spec.json

## Result (from sim.log)

| Metric | Value |
|---|---|
| Unit tests | 3/3 passed |
| Files generated for sync FIFO example | 8 files, 171 lines |
| Generation time | around 1 ms |
