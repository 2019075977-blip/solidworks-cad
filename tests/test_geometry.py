"""Run with plain Python for input checks or an OCP environment for full geometry checks."""
import importlib.util
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from model import normalize, load
from sheets import drawing_jobs

def example(name="flange-set"):
    return load(ROOT/"assets"/(name+".json"))


class Parameters(unittest.TestCase):
    def test_assembly(self):
        model=normalize(example())
        self.assertEqual(len(model["items"]),10)
        self.assertEqual(len(model["checks"]),5)
        self.assertAlmostEqual(model["assembly_volume"],659322.154634,5)

    def test_tutorial_plate(self):
        sample=example("tutorial-plate")
        page=ROOT/"docs/tutorial.md"
        if page.is_file():
            text=page.read_text(encoding="utf8")
            self.assertEqual(sample,json.loads(re.search(r"~~~json\s+(.+?)\s*~~~",text.replace(chr(96),"~"),re.S)[1]))
        p=normalize(sample)["parts"][0]
        self.assertEqual(p["min_web"],14)
        self.assertAlmostEqual(p["volume"],(200*120-4*math.pi*6**2)*12)
        sample["parts"][0]["min_wall"]=15
        with self.assertRaises(ValueError):
            normalize(sample)

    def test_incorrect_units(self):
        job=example()
        job["units"]="inch"
        with self.assertRaises(ValueError):
            normalize(job)

    def test_part_crossing_bore(self):
        job=example()
        job["parts"][0]["pcd"]=62
        with self.assertRaises(ValueError):
            normalize(job)

    def test_off_center_and_uncovered_hole(self):
        for xyz in ([0.1,0,0],[0,0,3]):
            job=example()
            job["assembly"]["items"][3]["xyz"]=xyz
            with self.assertRaises(ValueError):
                normalize(job)

    def test_clearance(self):
        job=example()
        job["parts"][-1]["sections"][0][0]=13.99
        with self.assertRaises(ValueError):
            normalize(job)

    def test_duplicate_identifiers(self):
        job=example()
        job["parts"][1]["id"]="fl-101"
        with self.assertRaises(ValueError):
            normalize(job)

    def test_legitimate_steps(self):
        p=normalize(example())["parts"][3]
        self.assertEqual([s["offset"] for s in p["profiles"]],[0,36])
        self.assertEqual(p["length"],42)

    def test_plate_view(self):
        doc,errors=drawing_jobs(normalize(example("plate")),ROOT)
        self.assertFalse(errors)
        sheet=doc["jobs"][0]
        self.assertEqual(sheet["rules"]["min_dimensions"],8)
        self.assertEqual(len(sheet["rules"]["holes"][0]["centers"]),4)


@unittest.skipUnless(importlib.util.find_spec("OCP"),"Open CASCADE environment required")
class Solids(unittest.TestCase):
    def test_roundtrip(self):
        from solids import build
        with tempfile.TemporaryDirectory() as folder:
            report=build(normalize(example()),Path(folder))
            self.assertEqual(report["collision"]["total_pairs"],45)
            self.assertEqual(report["collision"]["interferences"],0)
            self.assertEqual(report["models"]["FL-100"]["step_components"],10)
            self.assertEqual(report["models"]["FL-100"]["span_mm"],[160,160,44])
            for item in report["models"].values():
                self.assertLess(item["mesh_error_percent"],.2)

    def test_detect_interference(self):
        from solids import build
        job=example()
        job["assembly"]["items"][2]["xyz"][2]=18
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError) as ctx:
                build(normalize(job),Path(folder))
            self.assertGreater(ctx.exception.collision["interferences"],0)
            self.assertEqual(list(Path(folder).glob("*.step")),[])

    def test_projection(self):
        from solids import read_step,bounds
        from sheets import Sheet,general_views
        shape,count=read_step(ROOT/"examples/FL-101.step")
        self.assertEqual(count,0)
        s=Sheet(normalize(example()),"REF","参考图","1:2")
        general_views(s,shape,bounds(shape),True)
        dims=[ent for ent in s.e if ent[0]=="dim"]
        self.assertEqual(len(dims),2)
        self.assertEqual(sum(e[0]=="circle" for e in s.e),8)
        self.assertEqual(dims[0][-1],"%%c<>")

    def test_published_assembly(self):
        from solids import read_step,measure,audit_stl
        path=ROOT/"examples/FL-100.step"
        shape,n=read_step(path)
        self.assertEqual(n,10)
        actual=measure(shape,normalize(example())["assembly_volume"],10)
        mesh=audit_stl(path.with_suffix(".stl"),actual["volume_mm3"])
        self.assertLess(mesh["mesh_error_percent"],.2)


if __name__=="__main__":
    unittest.main()
