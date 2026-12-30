"""Remeasure declared Z-axis fits using cylindrical faces in a saved STEP assembly."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from model import coord, load, normalize, need
from bom import step_occurrences

EPS = 1e-5


def cylinders(shape):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopoDS import TopoDS
    from solids import bounds
    faces=[]
    explorer=TopExp_Explorer(shape,TopAbs_FACE)
    while explorer.More():
        face=TopoDS.Face_s(explorer.Current())
        explorer.Next()
        surface=BRepAdaptor_Surface(face)
        if surface.GetType()!=GeomAbs_Cylinder:
            continue
        cyl=surface.Cylinder()
        need(abs(cyl.Axis().Direction().Z())>1-1e-8,"仅验收竖直圆柱面")
        span=bounds(face)
        faces.append(dict(center=cyl.Location().Coord()[:2],diameter=2*cyl.Radius(),
                          low=span[2],high=span[5],internal=face.Orientation()==TopAbs_REVERSED))
    return faces


def measure_fits(plan,actual):
    items=plan["items"]
    parts={p["id"]:p for p in plan["parts"]}
    need(set(actual)=={x["tag"] for x in items},"STEP 装配实例增减")
    for x in items:
        record=actual[x["tag"]]
        need(record["label"]==x["part"]+" "+parts[x["part"]]["name"] and
             math.dist(record["xyz"],x["xyz"])<EPS and
             abs(math.remainder(record["angle"]-x["angle"],360))<EPS,"实例错配或变换异常 "+x["tag"])
    surfaces={key:cylinders(rec["shape"]) for key,rec in actual.items()}

    def host_holes(pid,bore=False):
        host,=[item for item in items if item["part"]==pid]
        spec=parts[pid]
        targets=[[0,0,spec["bore"]]] if bore else spec["holes"]
        found=[]
        remaining=[s for s in surfaces[host["tag"]] if s["internal"]]
        for h in targets:
            center=coord(host,h)[:2]
            candidates=[s for s in remaining if math.dist(s["center"],center)<EPS
                        and abs(s["diameter"]-h[2])<EPS]
            need(len(candidates)==1,"内孔缺失、歧义或直径不符 "+pid)
            hole=candidates[0]
            need(abs(hole["low"]-host["xyz"][2])<EPS and
                 abs(hole["high"]-hole["low"]-spec["length"])<EPS,"孔的轴向范围异常 "+pid)
            found.append(hole)
            remaining.remove(hole)
        return found

    checks=[]
    for rule in plan["assembly"].get("checks",[]):
        kind=rule["kind"]
        if kind=="aligned_patterns":
            a,b=host_holes(rule["a"]),host_holes(rule["b"])
            need(a and len(a)==len(b),"孔数不一致")
            for left in a:
                right=min(b,key=lambda p:math.dist(left["center"],p["center"]))
                error=math.dist(left["center"],right["center"])
                need(error<EPS,"孔系不同轴")
                b.remove(right)
                checks.append(dict(kind=kind,center_mm=left["center"],offset_mm=round(error,8)))
            continue
        need(kind in ("pin_clearance","bore_clearance"),"未知配合类型")
        holes=host_holes(rule["in"],kind=="bore_clearance")
        for shaft in (item for item in items if item["part"]==rule["part"]):
            key=shaft["tag"]
            need(holes,"匹配孔数不足")
            hole=min(holes,key=lambda p:math.dist(p["center"],shaft["xyz"][:2]))
            holes.remove(hole)
            end=hole["low"]
            sections=[]
            for face in sorted(surfaces[key],key=lambda f:f["low"]):
                if face["internal"]:
                    continue
                low=max(face["low"],hole["low"])
                high=min(face["high"],hole["high"])
                if high-low<=EPS:
                    continue
                offset=math.dist(face["center"],hole["center"])
                gap=hole["diameter"]-face["diameter"]
                need(offset<EPS and low<=end+EPS,"配合轴偏心或轴向覆盖中断 "+key)
                need(rule.get("min",0)-EPS<=gap<=rule.get("max",1e6)+EPS,"实测间隙超限 "+key)
                sections.append(dict(diametral_gap_mm=round(gap,7),axis_error_mm=round(offset,8),
                                     overlap_mm=round(high-low,7)))
                end=max(end,high)
            need(sections and end>=hole["high"]-EPS,"轴未覆盖整个配合长度 "+key)
            checks.append(dict(kind=kind,shaft=key,host=rule["in"],sections=sections))
        need(not holes,"存在未配对通孔")
    return dict(scope="STATIC_STEP_FACES",native_mates_verified=False,
                counts=dict(Counter(row["kind"] for row in checks)),checks=checks)


def reconcile_native(rows,bom):
    expected=Counter()
    for item in bom["rows"]:
        need(type(item["qty"]) is int and item["qty"]>=0,"设计 BOM 数量无效")
        expected[item["id"].casefold()]+=item["qty"]
    observed=Counter()
    seen=set()
    for item in rows:
        name=item["part"]
        config=item["configuration"]
        need(isinstance(name,str) and name==Path(name).name and Path(name).suffix.lower()==".sldprt",
             "当前对账仅接受顶层独立零件文件")
        key=Path(name).stem.casefold()
        need(isinstance(config,str) and config.strip() and type(item["quantity"]) is int
             and item["quantity"]>0,"配置或原生数量无效")
        need(key not in seen,"同一图号包含重复行或多个配置，需独立映射")
        seen.add(key)
        observed[key]+=item["quantity"]
    need(observed and observed==expected and sum(observed.values())==bom["quantity"],
         "原生顶层数量与模型 BOM 不符")
    return dict(scope="FILE_KEY_QUANTITIES",types=len(observed),qty=sum(observed.values()),
                drawing_table_requires_reopen=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("job",type=Path)
    parser.add_argument("step",type=Path)
    parser.add_argument("--native-json",type=Path)
    parser.add_argument("--design-bom",type=Path)
    args=parser.parse_args()
    result=measure_fits(normalize(load(args.job)),step_occurrences(args.step,with_shapes=True))
    if args.native_json or args.design_bom:
        need(args.design_bom and args.native_json,"提供两种清单路径")
        result["reconciliation"]=reconcile_native(load(args.native_json),load(args.design_bom))
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
