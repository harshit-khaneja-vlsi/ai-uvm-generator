import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from uvm_gen import Spec, Signal, generate, coverage_feedback

EXAMPLE = Path(__file__).parent.parent / "examples" / "sync_fifo_spec.json"

class TestGenerate(unittest.TestCase):
    def test_example_generates_all_files(self):
        with tempfile.TemporaryDirectory() as d:
            r = generate(Spec.from_json(EXAMPLE), d)
            self.assertEqual(len(r["files"]), 8)
            for name in r["files"]:
                self.assertTrue((Path(d) / name).stat().st_size > 0, name)
            txn = (Path(d) / "sync_fifo_txn.sv").read_text()
            self.assertIn("rand bit [31:0] wr_data;", txn)
            self.assertNotIn("rand bit [31:0] rd_data;", txn)
            drv = (Path(d) / "sync_fifo_driver.sv").read_text()
            self.assertIn("vif.wr_en <= req.wr_en;", drv)
            self.assertNotIn("vif.rd_data", drv)

    def test_invalid_specs_rejected(self):
        with self.assertRaises(ValueError):
            Signal(name="bad name!")
        with self.assertRaises(ValueError):
            Spec(dut="x", signals=[Signal("a"), Signal("a")]).validate()
        with self.assertRaises(ValueError):
            Spec(dut="x", signals=[Signal("o", dir="output")]).validate()

    def test_coverage_feedback(self):
        fb = coverage_feedback({"full": 3, "empty": 0, "wrap": 0})
        self.assertEqual(len(fb), 2)
        self.assertIn("empty", fb[0])

if __name__ == "__main__":
    unittest.main(verbosity=2)
