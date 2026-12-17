"""DUT spec classes. Input JSON is converted to these first,
so wrong names/widths fail early instead of generating bad SV."""
from __future__ import annotations
import json, re
from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class Signal:
    name: str
    width: int = 1
    dir: str = "input"          # input | output (from DUT perspective)
    def __post_init__(self):
        if not re.fullmatch(r"[a-zA-Z_]\w*", self.name):
            raise ValueError(f"bad signal name {self.name!r}")
        if self.width < 1:
            raise ValueError("width must be >= 1")
        if self.dir not in ("input", "output"):
            raise ValueError("dir must be input/output")

@dataclass
class Spec:
    dut: str
    clock: str = "clk"
    reset: str = "rst_n"
    signals: list = field(default_factory=list)
    num_txns: int = 500
    @classmethod
    def from_json(cls, path):
        d = json.loads(Path(path).read_text())
        sigs = [Signal(**s) for s in d.pop("signals", [])]
        return cls(signals=sigs, **d)
    def validate(self):
        if not re.fullmatch(r"[a-zA-Z_]\w*", self.dut):
            raise ValueError("bad dut name")
        names = [s.name for s in self.signals]
        if len(names) != len(set(names)):
            raise ValueError("duplicate signal names")
        if not any(s.dir == "input" for s in self.signals):
            raise ValueError("need at least one DUT input to drive")
        return self
