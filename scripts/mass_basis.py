"""Independently reconcile SI density, STEP volumes and item mass for review jobs."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from decimal import Decimal
from model import load,need
from solids import read_step,measure


def mass(volume, density, length_units, density_units):
    need(length_units=="mm" and density_units=="kg/m3","只接收 mm 和 kg/m3，单位不符")
    for value in (volume,density):
        need(type(value) in (int,float) and math.isfinite(value) and value>0,"无效体积或密度")
    return float(Decimal(str(volume))*Decimal(str(density))/Decimal(1000000000))


def audit(job_path, models, bom_path, source):
    task=load(job_path)
    bom=load(bom_path)
    need(bool(source["reference"]) and bool(source["material_basis"]),"必须注明密度来源与材料依据")
    need(source["scope"]=="TEACHING_ONLY","此工具只复核教学参数")
    need(task["project"]==bom["project"],"项目图号不符")
    parts={p["id"]:p for p in task["parts"]}
    need(len(parts)==len(task["parts"])==len(bom["rows"]),"BOM 行数与件号数量不符")
    checks=[]
    for row in bom["rows"]:
        key=row["id"]
        need(key in parts and Path(key).name==key and key not in (".",".."),"未知或重复图号")
        item=parts.pop(key)
        density=item.get("density_kg_m3")
        need(density==row["density"]==source["kg_per_m3"],"任务、参考密度与 BOM 密度不符")
        file=(models/(key+".step")).resolve(strict=True)
        need(file.is_relative_to(models.resolve()),"引用超出模型目录")
        shape,_=read_step(file)
        volume=measure(shape,None,1)["volume_mm3"]
        unit_mass=mass(volume,density,task["units"],source["unit"])
        need(type(row["qty"]) is int and row["qty"]>0,"件数无效")
        need(abs(volume-row["volume"])<1e-5 and abs(unit_mass-row["mass"])<1e-7 and
             abs(unit_mass*row["qty"]-row["total"])<1e-7,"实测体积或质量汇总不符 "+key)
        checks.append(dict(part=key,volume_mm3=volume,mass_kg=unit_mass,qty=row["qty"],
                           sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    total=math.fsum(x["mass_kg"]*x["qty"] for x in checks)
    need(checks and sum(x["qty"] for x in checks)==bom["quantity"] and
         abs(total-bom["mass_kg"])<1e-7,"BOM 总质量或件数异常")
    return dict(checked=checks,project=task["project"],kg=round(total,9),
                scope="THEORETICAL_ONLY",release="HOLD",basis=source)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("job",type=Path)
    cli.add_argument("models",type=Path)
    cli.add_argument("bom",type=Path)
    cli.add_argument("--basis",type=Path,default=Path(__file__).resolve().parents[1]/"assets/density-basis.json")
    opts=cli.parse_args()
    print(json.dumps(audit(opts.job,opts.models,opts.bom,load(opts.basis)),ensure_ascii=False,indent=2))
