import sys
import unittest
import importlib.util
import math
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from model import load,normalize
from sizing import evaluate
from series import compute,expand
from bom import changes


class Release(unittest.TestCase):
    def test_family(self):
        variants=expand(ROOT/"assets/family.json")
        self.assertEqual(list(variants),["A","B"])
        self.assertAlmostEqual(normalize(variants["B"])["assembly_volume"],672659.28359,5)
        with self.assertRaises(ValueError):compute("a.b()",{})

    def test_air(self):
        results=evaluate(load(ROOT/"assets/sizing.json"))
        self.assertEqual(len(results),8)
        self.assertTrue(all(all(row["checks"].values()) for row in results.values()))
        self.assertAlmostEqual(results["cylinder"]["values"]["required_N"],229.4453784)
        self.assertEqual(results["clamp"]["values"]["bore_mm"],50)
        self.assertFalse(evaluate(load(ROOT/"assets/bearing-rejected.json"))["bearing"]["checks"]["目标寿命"])

    def test_bad_efficiency(self):
        data=load(ROOT/"assets/sizing.json")
        data["screw"]["efficiency"]=1.1
        with self.assertRaises(ValueError):evaluate(data)

    @unittest.skipUnless(importlib.util.find_spec("OCP"),"OCP required")
    def test_step_bom(self):
        from solids import build
        from bom import build_bom
        p=normalize(load(ROOT/"assets/sleeve.json"))
        with TemporaryDirectory() as d:
            folder=Path(d)
            models=folder/"三维模型"
            models.mkdir()
            result=build(p,models)
            b=build_bom(folder,p,result)
            self.assertEqual((b["types"],b["quantity"]),(2,2))
            self.assertAlmostEqual(b["mass_kg"],1.538768742,7)

    @unittest.skipUnless(importlib.util.find_spec("OCP"),"OCP required")
    def test_no_exit_interference(self):
        from industrial import config,Machine,clash_test,deepcopy
        p,loads=config(ROOT/"assets/automation.json")
        m=Machine(p,loads)
        self.assertEqual(len(m.items),21)
        for f in [0,.25,.5,.75,1]:
            poses=deepcopy(m.items)
            for i in poses:
                delta=m.movements.get(i["tag"],[0,0,0])
                i["xyz"]=[a+f*b for a,b in zip(i["xyz"],delta)]
            self.assertEqual(clash_test(poses,m.shapes)["interferences"],0)


if __name__=="__main__":
    unittest.main()
