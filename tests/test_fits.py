"""Positive and rejection cases for measured static fits and neutral BOM reconciliation."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from bom import step_occurrences
from fit_readback import measure_fits, reconcile_native
from model import load,normalize


class Readback(unittest.TestCase):
    def setUp(self):
        self.job=normalize(load(ROOT/"assets/flange-set.json"))
        self.parts=step_occurrences(ROOT/"examples/FL-100.step",with_shapes=True)

    def test_actual_step(self):
        result=measure_fits(self.job,self.parts)
        self.assertEqual(result["counts"],{"aligned_patterns":6,"pin_clearance":12,"bore_clearance":2})
        self.assertFalse(result["native_mates_verified"])
        gaps=[x["diametral_gap_mm"] for row in result["checks"] for x in row.get("sections",[])]
        self.assertEqual(gaps,[.2]*14)

    def test_shifted_shape_with_unchanged_labels(self):
        keys=[item["tag"] for item in self.job["items"] if item["part"]=="FL-105"]
        self.parts[keys[0]]["shape"]=self.parts[keys[1]]["shape"]
        with self.assertRaises(ValueError):
            measure_fits(self.job,self.parts)

    def test_incompatible_allowance(self):
        for case in self.job["assembly"]["checks"]:
            if case["kind"]=="pin_clearance":
                case["max"]=.18
        with self.assertRaises(ValueError):
            measure_fits(self.job,self.parts)

    def test_quantity_and_configuration(self):
        # Synthetic interface records exercise the parser only.
        design=dict(rows=[dict(id="F",qty=1),dict(id="P",qty=6)],quantity=7)
        simulated=[dict(part="F.SLDPRT",configuration="Default",quantity=1),
                   dict(part="P.SLDPRT",configuration="Default",quantity=6)]
        self.assertEqual(reconcile_native(simulated,design)["qty"],7)
        for change in [dict(quantity=5),dict(quantity=True),dict(part="X.SLDPRT"),dict(configuration="")]:
            other=copy.deepcopy(simulated)
            other[1].update(change)
            with self.assertRaises(ValueError):
                reconcile_native(other,design)
        simulated[1]["quantity"]=3
        simulated.append(dict(part="P.SLDPRT",configuration="B",quantity=3))
        with self.assertRaises(ValueError):
            reconcile_native(simulated,design)
