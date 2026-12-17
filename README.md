# UVM Testbench Generator

Small Python tool. Give it a JSON spec of a DUT (name, clock, reset, signals with direction and width) and it writes the UVM skeleton for that DUT: interface, sequence item, driver, monitor, scoreboard, coverage, agent, env and test. I made this because writing the same UVM boilerplate again and again is slow and copy-paste mistakes are easy; the interesting part should be the DUT-specific checking, not the plumbing.

## How I divided it

| File | What it does |
|---|---|
| `src/uvm_gen.py` | top file / CLI, joins everything |
| `src/spec.py` | Signal and Spec classes, input checking |
| `src/templates.py` | SystemVerilog templates |
| `src/generator.py` | generate() + coverage feedback helper |

```
spec.json --> spec.py (check input) --> generator.py
                                            |
                                     templates.py
                                            |
                                            v
                                     generated .sv files
```

Only the Python standard library is used, no extra packages. The coverage feedback part reads a `{bin: hits}` report and lists which bins were missed, so I know what to add in the next run.

## Run

```
make sim
```

or directly:

```
python3 src/uvm_gen.py --help
```

## Result

- Generated the UVM skeleton from a JSON DUT spec (interface, sequence item, driver, monitor, scoreboard, coverage, agent, env, test)
- Unit tests: 3/3 passed
