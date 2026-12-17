# UVM Testbench Generator
Spec-driven generator that emits a UVM environment skeleton from a
JSON DUT specification: interface, transaction (DUT inputs `rand`),
driver, monitor, scoreboard with coverpoints, agent/env, random
sequence, test and tb_top. Includes a coverage-feedback helper that
reads a coverage report ({bin: hits}) and ranks unhit bins into
next-sequence suggestions - the hook where a heuristic/LLM policy
plugs in to close coverage iteratively.

Stdlib-only Python (dataclass validation, string templates); no
third-party dependencies.

## Run
    make test       # unit tests
    make gen        # generate env for examples/sync_fifo_spec.json

## Measured results (see sim.log)
| Metric | Value |
|---|---|
| Unit tests | 3/3 passed |
| Files generated for sync-FIFO example | 8 files, 171 lines |
| Generation time | ~1.3 ms |
