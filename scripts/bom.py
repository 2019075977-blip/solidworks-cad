"""Manufacturing BOM with occurrence, assembly STEP, mass and drawing cross-checks."""
from pathlib import Path
from collections import Counter
import argparse,csv,math,json,hashlib
from model import normalize,load,write,need,size_text

COLUMNS=["序号","图号","零件名称","零件版次","规格 mm","数量","单位","来源","材料牌号","材料标准","单件体积 mm³",
         "给定密度 kg/m³","理论单重 kg","理论总重 kg","热处理","表面处理","图纸索引","备注","复核状态"]


def harmless(v):
    if not isinstance(v,str):
        return v
    if v.lstrip()[:1] in ("=","+","-","@"):
        return "'"+v
    return v


def csv_new(path,columns,rows):
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([harmless(v) for v in row])
    with path.open(encoding="utf-8-sig",newline="") as f:
        read=list(csv.reader(f))
    expected=[[str(harmless(x)) if x is not None else "" for x in row] for row in [columns,*rows]]
    need(read==expected,"CSV 保存后数据不一致")


def step_occurrences(path, *, with_shapes=False):
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDataStd import TDataStd_Name
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDocStd import TDocStd_Document
    from OCP.TDF import TDF_Label,TDF_LabelSequence
    from OCP.IFSelect import IFSelect_RetDone
    doc=TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    reader=STEPCAFControl_Reader()
    reader.SetNameMode(True)
    need(reader.ReadFile(str(path))==IFSelect_RetDone and reader.Transfer(doc),"STEP 产品结构读取失败")
    tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots=TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    need(roots.Length()==1,"顶层装配数量异常")
    cs=TDF_LabelSequence()
    tool.GetComponents_s(roots.Value(1),cs,False)
    def name(label):
        attr=TDataStd_Name()
        need(label.FindAttribute(TDataStd_Name.GetID_s(),attr),"STEP 缺少名称")
        return attr.Get().ToExtString()
    result={}
    for i in range(1,cs.Length()+1):
        inst=cs.Value(i)
        ref=TDF_Label()
        need(tool.GetReferredShape_s(inst,ref) and not tool.IsAssembly_s(ref),"嵌套装配需展开后再验收")
        tag=name(inst)
        need(tag not in result,"STEP 装配实例代号重复")
        tr=tool.GetLocation_s(inst).Transformation()
        need(all(abs(tr.Value(i,3)-(1 if i==3 else 0))<1e-7 for i in range(1,4)) and
             not tr.IsNegative() and abs(tr.ScaleFactor()-1)<1e-7,
             "此任务只接受无缩放、绕 Z 轴的刚体实例 "+tag)
        result[tag]={"label":name(ref),"xyz":list(tr.TranslationPart().Coord()),
                     "angle":math.degrees(math.atan2(tr.Value(2,1),tr.Value(1,1)))}
        if with_shapes:
            result[tag]["shape"]=tool.GetShape_s(inst)
    return result


def drawing_rows(plan,path,rows):
    import ezdxf
    doc=ezdxf.readfile(path)
    a,b=map(float,plan["assembly"].get("scale","1:1").split(":"))
    pos={}
    for txt in doc.modelspace().query("TEXT"):
        p=txt.dxf.align_point if txt.dxf.hasattr("align_point") else txt.dxf.insert
        key=(round(p.x*a/b,4),round(p.y*a/b,4))
        pos.setdefault(key,[]).append(txt.dxf.text)
    for n,r in enumerate(rows,1):
        expected=[str(n),r["id"],r["name"],str(r["qty"])]
        for x,target in zip([322,344.5,379,406.5],expected):
            need(pos.get((x,55+12*n))==[target],f"独立总装 DXF 明细与 BOM 不符 {n} / {target}")
    leaders=plan["assembly"].get("axial_sheet",{}).get("leaders",[])
    for pid,view,tip,at in leaders:
        item=next(r for r in rows if r["id"]==pid)
        need(str(item["index"]) in pos.get(tuple(at),[]),"图纸引出序号不符")
    return len(rows)


def compute(plan,folder,report,grid=True):
    from solids import read_step,measure
    project=plan["project"]
    parts=plan["parts"]
    conf=plan["revision"]
    items=plan["items"]
    quantities=Counter(x["part"] for x in items)
    models=folder/"三维模型"
    occurrences=[]
    verified=[]
    if items:
        real=step_occurrences(models/(project+".step"))
        need(len(real)==len(items),"STEP 与装配清单实例数量不同")
        for item in items:
            found=real.get(item["tag"])
            p=next(p for p in parts if p["id"]==item["part"])
            need(found and found["label"]==p["id"]+" "+p["name"],"STEP 图号或名称错配 "+item["tag"])
            need(math.dist(found["xyz"],item["xyz"])<1e-5 and
                 abs(math.remainder(found["angle"]-item["angle"],360))<1e-5,
                 "STEP 实例位置或角度不符 "+item["tag"])
            occurrences.append([item["tag"],p["id"],*[round(n,7) for n in found["xyz"]],round(found["angle"],7)])
        verified.append("STEP 顶层实例名、图号、数量、位置及绕 Z 角度")
    rows=[]
    blockers=["需要设计、校核和批准记录"]
    if plan["demo"]:
        blockers.append("示例项目不得签发")
    for n,p in enumerate(parts,1):
        ident=p["id"]
        qty=quantities[ident] if items else 1
        body,_=read_step(models/(ident+".step"))
        volume=measure(body,p["volume"],1)["volume_mm3"]
        density=p["density_kg_m3"]
        mass=volume*density/1e9 if density else None
        metadata=p["source"].get("bom",{})
        gaps=[]
        for key,title in (("source","来源"),("material_standard","材料标准"),("heat","热处理"),
                          ("finish","表面处理"),("revision","零件版次")):
            if not metadata.get(key) or metadata[key] in ("待定","未知","待核","—"):
                gaps.append(title)
        if not p["material"] or p["material"] in ("待定","未知","—"):
            gaps.append("材料牌号")
        if not density:
            gaps.append("密度")
        if not qty:
            gaps.append("装配中无实例")
        drw=folder/"二维工程图"/ident/(ident+".dxf")
        if not drw.is_file():
            gaps.append("配套图")
        if gaps:
            blockers.append(ident+" 待核 "+"、".join(gaps))
        rows.append(dict(index=n,id=ident,name=p["name"],revision=metadata.get("revision",conf),
             spec=size_text(p),qty=qty,unit="件",source=metadata.get("source","待定"),
             material=p["material"] or "待定",standard=metadata.get("material_standard","待定"),
             volume=volume,density=density,mass=round(mass,10) if mass else None,
             total=round(mass*qty,10) if mass else None,heat=metadata.get("heat","待定"),
             finish=metadata.get("finish","待定"),drawing=drw.relative_to(folder).as_posix() if drw.is_file() else "",
             note=metadata.get("note",""),status="待核" if gaps else "待签审"))
    verified.append("逐件 STEP 实体体积和输入尺寸")
    all_weights=all(x["total"] is not None for x in rows if x["qty"])
    weight=sum(r["total"] for r in rows if r["qty"]) if all_weights else None
    if items:
        actual=measure(read_step(models/(project+".step"))[0],plan["assembly_volume"],len(items))
        need(math.isclose(sum(x["qty"]*x["volume"] for x in rows),actual["volume_mm3"],abs_tol=2e-5),"装配与 BOM 体积不合")
        if weight is not None:
            need(math.isclose(report["models"][project]["mass_kg"],weight,abs_tol=1e-7),"装配与 BOM 理论质量不合")
        verified.append("总装体积"+("和给定密度下的理论质量" if weight is not None else "，未提供完整密度"))
    sheet=folder/"二维工程图"/project/(project+".dxf")
    if grid and items and sheet.exists():
        drawing_rows(plan,sheet,rows)
        verified.append("总装图明细表的序号、图号、名称、数量与已布置引出序号")
    elif grid and items:
        blockers.append("未回读配套总装图 BOM")
    if report.get("errors"):
        blockers.append("存在上游任务失败")
    return dict(project=project,revision=conf,rows=rows,instances=occurrences,types=len(rows),
                quantity=sum(r["qty"] for r in rows),mass_kg=round(weight,9) if weight is not None else None,
                checked=verified,release_blockers=blockers,release_status="待签审，禁止据此直接采购或制造")


def build_bom(folder,plan=None,report=None,destination=None):
    if not plan:
        plan=normalize(load(folder/"job.json"))
    if not report:
        report=load(folder/"report.json")
    data=compute(plan,folder,report)
    dest=destination or folder/"BOM"
    dest.mkdir(parents=True,exist_ok=False)
    csv_new(dest/"BOM.csv",COLUMNS,[list(row.values()) for row in data["rows"]])
    csv_new(dest/"instances.csv",["实例号","图号","X mm","Y mm","Z mm","绕 Z 角度 °"],data["instances"])
    write(dest/"BOM.json",data)
    need(load(dest/"BOM.json")==data,"BOM 回读失败")
    msg=["# "+data["project"]+"　物料清单复核","",
         f'共 {data["types"]} 种、{data["quantity"]} 件。',
         "理论总质量 "+(f'{data["mass_kg"]:.8f} kg' if data["mass_kg"] is not None else "未计算，缺少密度。"),
         "","## 已核","",*["- "+s for s in data["checked"]],"","## 放行前缺项","",
         *["- "+s for s in data["release_blockers"]],"",data["release_status"]]
    (dest/"核对记录.md").write_text("\n".join(msg)+"\n",encoding="utf-8")
    return data


def changes(old,new,path):
    a,b=load(old),load(new)
    need(a["project"]==b["project"],"不同项目不可直接做版次差异")
    left={r["id"]:r for r in a["rows"]}
    right={r["id"]:r for r in b["rows"]}
    rows=[]
    for key in sorted(set(left)|set(right)):
        x=left.get(key,{})
        y=right.get(key,{})
        keys=("name","spec","qty","material","standard","volume","density","source","heat","finish")
        diff=[k for k in keys if x.get(k)!=y.get(k)]
        state="新增" if not x else "移除" if not y else ("变更" if diff else "未变")
        delta=round(y.get("total",0)-x.get("total",0),10) if x.get("total",0) is not None and y.get("total",0) is not None else None
        rows.append([key,state," / ".join(diff),x.get("spec"),y.get("spec"),x.get("qty"),y.get("qty"),delta])
    csv_new(path,["图号","分类","变动字段","原规格 mm","新规格 mm","原数量","新数量","理论质量变化 kg"],rows)
    return rows


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(dest="action",required=True)
    make=sub.add_parser("build")
    make.add_argument("project",type=Path)
    make.add_argument("out",type=Path)
    make.add_argument("--excel",action="store_true")
    diff=sub.add_parser("diff")
    diff.add_argument("old",type=Path)
    diff.add_argument("new",type=Path)
    diff.add_argument("out",type=Path)
    args=cli.parse_args()
    if args.action=="build":
        obj=build_bom(args.project,destination=args.out)
        if args.excel:
            from bom_excel import export
            export(args.out/"BOM.json",args.out/"BOM.xlsx")
        print(obj["project"],obj["quantity"],obj["mass_kg"])
    else:
        print(changes(args.old,args.new,args.out))
