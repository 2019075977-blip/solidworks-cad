"""SOLIDWORKS native automation plus verified neutral mechanical deliverables."""
import argparse
import csv
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode=True
from model import normalize,load,write,need,bom,code,nice,string
import native

ROOT=Path(__file__).resolve().parents[1]
OCP_PACKAGE="cadquery-ocp-novtk==7.9.3.1.1"
ERRORS=(ValueError,KeyError,IndexError,ArithmeticError,TypeError,AttributeError,
        ImportError,RuntimeError,OSError,subprocess.SubprocessError)


def environment():
    if importlib.util.find_spec("OCP"):
        return Path(sys.executable)
    if os.environ.get("SW_CAD_PYTHON"):
        exe=Path(os.environ["SW_CAD_PYTHON"]).resolve()
        need(exe.is_file(),"SW_CAD_PYTHON 不存在")
        return exe
    for root in (Path.cwd(),ROOT.parent,ROOT.parent.parent):
        folder=root/".solidworks-runtime"
        exe=folder/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        if (folder/"pyvenv.cfg").is_file() and exe.is_file():
            return exe.absolute()
    return None


def cad_script():
    declared=os.getenv("AUTOCAD_PLOT_SCRIPT")
    files=[Path(declared)] if declared else [
        ROOT.parent/"autocad-skill"/"scripts"/"cad.py",
        Path.home()/".agents"/"skills"/"autocad-skill"/"scripts"/"cad.py",
        Path(os.getenv("CODEX_HOME",str(Path.home()/".codex")))/"skills"/"autocad-skill"/"scripts"/"cad.py"]
    return next((p.resolve() for p in files if p.is_file()),None)


def prepare():
    folder=Path.cwd()/".solidworks-runtime"
    need(not folder.exists(),f"环境已存在，未覆盖 {folder}")
    subprocess.run([sys.executable,"-m","venv","--without-pip",str(folder)],check=True)
    exe=folder/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    subprocess.run([sys.executable,"-m","pip","--python",str(exe),"install","--only-binary=:all:",
                    "--disable-pip-version-check",OCP_PACKAGE,"ezdxf==1.4.3","pypdf>=6.2,<7",
                    "pywin32>=310;sys_platform=='win32'"],check=True)
    subprocess.run([str(exe),"-B","-c","import OCP; print(OCP.__version__)"],check=True)
    print(exe)


def fresh(wanted):
    wanted=wanted.resolve()
    need(bool(wanted.name),"输出目录不得是磁盘根目录")
    for n in range(10000):
        target=wanted if n==0 else wanted.with_name(wanted.name+f"_{n:03d}")
        try:
            target.mkdir(parents=True)
            return target
        except FileExistsError:
            continue
    raise ValueError("同名输出目录过多")


def doctor(args):
    exe=environment()
    cad=cad_script()
    facts={"native":native.detect(args.interop),"python":str(exe) if exe else None,
           "ocp":None,"drawing_script":str(cad) if cad else None}
    if exe:
        r=subprocess.run([str(exe),"-B","-c","import OCP;print(OCP.__version__)"],capture_output=True,timeout=30)
        facts["ocp"]=r.stdout.decode("utf8","replace").strip() if r.returncode==0 else "环境未就绪，需安装 "+OCP_PACKAGE
    if cad:
        # Only check for binaries. This never starts AutoCAD or connects to a COM session.
        r=subprocess.run([sys.executable,"-B","-c",
                "import engine,checks;print(engine.autocad());print(engine.seed());print(checks.poppler('pdfinfo'));print(checks.poppler('pdftoppm'))"],
                cwd=cad.parent,env={**os.environ,"PYTHONUTF8":"1"},capture_output=True,timeout=30)
        facts["drawing_dependencies"]=(r.stdout if r.returncode==0 else r.stderr).decode("utf8","replace").splitlines()[-4:]
    print(json.dumps(facts,ensure_ascii=False,indent=2))


def invoke_cad(out,batch):
    cad=cad_script()
    need(cad,"找不到 autocad-skill 的 scripts/cad.py")
    need(batch["jobs"],"没有可生成的二维任务")
    task=out/"drawing-jobs.json"
    write(task,batch)
    folder=out/"二维工程图"
    proc=subprocess.run([sys.executable,"-B",str(cad),"run",str(task),"-o",str(folder)],
                        env={**os.environ,"PYTHONUTF8":"1"},capture_output=True)
    log=(proc.stdout+proc.stderr).decode("utf-8","replace")
    (out/"AutoCAD.log").write_text(log,encoding="utf-8")
    print(log[-1200:].strip(),flush=True)
    need((folder/"report.json").exists(),"AutoCAD 未返回校核报告 "+log[-450:])
    data=load(folder/"report.json")
    wanted=[j["id"] for j in batch["jobs"]]
    need([j["id"] for j in data]==wanted,"二维报告图号不匹配")
    for rec in data:
        if rec.get("error"):
            continue
        ident=rec["id"]
        for ext in (".dwg",".dxf",".pdf"):
            p=folder/ident/(ident+ext)
            need(p.is_file() and p.stat().st_size>128, f"输出缺失 {p}")
    return data


def drawing_set(plan,out,models,result):
    from sheets import drawing_jobs
    batch,errors=drawing_jobs(plan,models)
    result["errors"].extend(f"{k} 制图失败，{v}" for k,v in errors.items())
    rows=invoke_cad(out,batch)
    for row in rows:
        if row.get("error"):
            result["errors"].append(row["id"]+" "+row["error"])
            continue
        ident=row["id"]
        cad=row["cad"]
        page=row["pages"][0]
        result["sheets"][ident]=dict(paper=page["paper"],scale=page["scale"],page_mm=page["page_mm"],
            dimensions=[round(m,6) for m in cad["measurements"]],warnings=row.get("warnings",[]))


def update(out,plan,result):
    write(out/"report.json",result)
    lines=["# "+plan["project"]+"　"+plan["title"],"",
           "本记录分别列出三维实体、工程图和 SOLIDWORKS 原生文件的实际结果。"]
    if plan["demo"]:
        lines+=["","**演示用途**　尺寸及间隙仅用于演示。材料、工艺与公差未经生产设计或签审。"]
    lines+=["","## 输出状态","",f'- SOLIDWORKS 原生文件　{result["native_status"]}',
            f'- STEP 与 STL　{len(result.get("models",{}))} 组',f'- AutoCAD 配套工程图　{len(result["sheets"])} 张']
    if plan["standards"]:
        lines+=["- 参考清单　"+"、".join(plan["standards"])]
    if result.get("models"):
        lines+=["","## 实体与网格读回","","| 图号 | 实体数 | 外形 mm | 体积 mm³ | STL 三角片 | 体积偏差 |",
                "|---|---:|---|---:|---:|---:|"]
        for key,res in result["models"].items():
            dim=" × ".join(nice(n) for n in res["span_mm"])
            lines.append(f'| {key} | {res["solids"]} | {dim} | {res["volume_mm3"]:,.3f} | {res["triangles"]:,} | {res["mesh_error_percent"]:.4f}% |')
        for key,res in result["models"].items():
            if res.get("mass_kg") is not None:
                lines+=["",f'{key} 按给定密度计算的理论质量 {res["mass_kg"]:.7f} kg。']
            if "iges" in res:
                lines+=["",f'{key} 的 IGES 已回读，实体数 {res["iges"]["solids"]}，体积 {res["iges"]["volume_mm3"]:.4f} mm³。']
        lines+=["","按毫米读取 STEP，并比较实体数量、体积与包围盒。单件 STL 检查有向边配对，网格默认按毫米解释。"]
    cl=result.get("collision")
    if cl:
        verdict=f'发现 {cl["interferences"]} 对组件干涉，已停止出图' if cl["interferences"] else "未检测到超过脚本阈值的正体积重叠"
        lines+=["","## 装配校核","",
                f'- 共 {cl["total_pairs"]} 对组件。包围盒筛选后对 {cl["boolean_pairs"]} 对进行实体求交，{verdict}。']
        if plan["project"] in result["models"]:
            lines+=["- 总装 STEP 保留组件层次。总装 STL 是多实体预览，按零件制造或打印时使用单件文件。"]
        lines+=["- "+m for m in plan["checks"]]
    if result["sheets"]:
        lines+=["","## 配套工程图","","| 图号 | 图幅 | 主比例 | 尺寸读数 mm |","|---|---|---|---|"]
        for key,res in result["sheets"].items():
            measurements="、".join(nice(m) for m in res["dimensions"]) or "仅示外形，未标尺寸"
            lines.append(f'| {key} | {res["paper"]} | {res["scale"]} | {measurements} |')
        lines+=["","纸张尺寸、文字替代提示、图层与标注检查详见 [二维校核记录](二维工程图/校核记录.md)。"]
    if "bom" in result:
        b=result["bom"]
        lines+=["","## 物料清单","",f'已核对 {b["types"]} 种、{b["quantity"]} 件。详见 [BOM 核对记录](BOM/核对记录.md)。',
                f'尚有 {len(b["release_blockers"])} 条待核或放行条件。']
    if result.get("warnings"):
        lines+=["","## 需复核",""]+["- "+s for s in result["warnings"]]
    if result.get("errors"):
        lines+=["","## 未通过",""]+["- "+s for s in result["errors"]]
    lines+=["","## 适用范围","","自动检查不覆盖完整标准条款、运动配合、强度和可制造性。正式出图仍需核对项目模板、视图、基准、尺寸链、技术要求、明细与签审。",""]
    (out/"校核记录.md").write_text("\n".join(lines),encoding="utf-8")


def build(args,raw,plan):
    env=native.detect(args.interop)
    neutral=args.mode in ("both","neutral") or (args.mode=="auto" and (environment() or not env["ready"]))
    want_native=args.mode in ("both","native") or (args.mode=="auto" and env["ready"])
    if args.only_native:
        need(args.mode=="native","--only-native 需搭配 --mode native")
    need(not args.excel or neutral,"--excel 需要交换模型的已核对 BOM，原生 BOM 请另走 native 数据表接口")
    need(not (args.drawings=="required" and not neutral),"AutoCAD 配套图需要同时生成交换模型")
    out=fresh(args.out or Path(plan["project"]+"-输出"))
    print(out,flush=True)
    write(out/"job.json",raw)
    api=native.configure(plan,args)
    write(out/"native-plan.json",api)
    bom(plan,out)
    result=dict(project=plan["project"],errors=[],warnings=[],sheets={},models={},
                native_status="未请求" if args.mode=="neutral" else "未发现可用的 SOLIDWORKS，原生任务已准备，尚未生成")
    ok=True
    if neutral:
        try:
            from solids import build as solids_build
            models=out/"三维模型"
            models.mkdir()
            result.update(solids_build(plan,models))
        except ImportError as exc:
            ok=False
            result["errors"].append(f"交换模型依赖缺失，{exc}。可用 setup 配置隔离环境")
        except ERRORS as exc:
            if getattr(exc,"collision",None):
                result["collision"]=exc.collision
            result["errors"].append(f"三维验证未通过，{exc}")
            ok=False
        if result["models"]:
            try:
                from viewer import build_viewer
                build_viewer(plan,models,out/"三维预览.html")
            except ERRORS as exc:
                result["errors"].append(f"预览生成失败，{exc}")
            if args.drawings!="off":
                if cad_script() or args.drawings=="required":
                    try:
                        drawing_set(plan,out,models,result)
                    except ERRORS as exc:
                        result["errors"].append("二维出图失败，"+str(exc))
                elif not want_native:
                    result["warnings"].append("未找到 AutoCAD 配套技能，本次仅输出三维文件")
    if result.get("models"):
        try:
            if plan["items"] and plan["assembly"].get("checks"):
                from fit_readback import measure_fits
                from bom import step_occurrences
                assembly_file=out/"三维模型"/(plan["project"]+".step")
                result["fit_readback"]=measure_fits(plan,step_occurrences(assembly_file,with_shapes=True))
            from bom import build_bom
            result["bom"]=build_bom(out,plan,result)
            if args.excel:
                from bom_excel import export
                export(out/"BOM/BOM.json",out/"BOM/BOM.xlsx")
                result["excel"]="BOM/BOM.xlsx"
        except ERRORS as exc:
            result["errors"].append("配合或 BOM 校核失败，"+str(exc))
            ok=False
    if want_native:
        if not ok:
            result["native_status"]="三维校核失败，未执行原生任务"
        else:
            try:
                report=native.invoke(api,out/"SOLIDWORKS",args.interop)
                if plan["items"] and result.get("bom"):
                    from fit_readback import reconcile_native
                    result["native_bom_readback"]=reconcile_native(report["native_bom"],result["bom"])
                result["native"]=report
                result["native_status"]=f'原生流程完成，共 {len(report["files"])} 个文件，详见 SOLIDWORKS/native-report.json'
                result["warnings"].extend(report["warnings"])
            except ERRORS as exc:
                result["errors"].append("原生流程失败，"+str(exc))
                result["native_status"]="未完成，请查原生记录。已生成的部分文件待核对"
    if not want_native and ok:
        result["warnings"].append("在已安装 SOLIDWORKS 的 Windows 上对 job.json 用 build --mode native 复跑")
    if plan["items"] and not result.get("collision"):
        result["warnings"].append("没有完成几何干涉检查，需检查装配实体")
    update(out,plan,result)
    print(result["native_status"])
    for e in result["errors"]:
        print(e,file=sys.stderr)
    return int(bool(result["errors"]))


def batch(args):
    src=args.input.resolve()
    files=sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in native.NATIVE
                 and not p.name.startswith("~$")) if src.is_dir() else [src]
    need(files and all(f.is_file() and f.suffix.lower() in native.NATIVE for f in files),
         "请选择 SLDPRT、SLDASM、SLDDRW 或含这些文件的目录")
    if args.flat:
        need(src.is_file() and src.suffix.lower()==".sldprt" and not args.make_drawing and not args.iges,
             "--flat 仅接受单个钣金零件，单独运行")
    out=fresh(args.out or Path("SOLIDWORKS-批量输出"))
    print(out,flush=True)
    reports=[]
    for f in files:
        record={"source":str(f)}
        try:
            before=native.checksum(f)
            copies=out/"work"/(f.stem+"-"+f.suffix[1:].upper())
            copies.mkdir(parents=True,exist_ok=False)
            copy=copies/f.name
            shutil.copyfile(f,copy)
            need(native.checksum(copy)==before,"工作副本与输入不一致")
            record["input_sha256"]=before
            record["reference_policy"]="仅处理副本，包含外链时需核对引用，失链不得放行"
            req=dict(schema=1,units="mm",source=str(copy),projection=args.projection,make_drawing=args.make_drawing,iges=args.iges,flat=args.flat,
                     configuration=args.configuration if f.suffix.lower()!=".slddrw" else "")
            api=native.configure(req,args)
            record["result"]=native.invoke(api,out/(f.stem+"-"+f.suffix[1:].upper()),args.interop)
            need(native.checksum(f)==before,"原文件发生改变")
            record["original_verified"]=True
        except ERRORS as exc:
            record["error"]=str(exc)
        reports.append(record)
        print(f.name,record.get("error","已完成"),flush=True)
        write(out/"batch-report.json",reports)
    return int(any("error" in r for r in reports))


def from_step(args):
    from solids import read_step,measure,mesh,bounds
    from sheets import Sheet,general_views,fit_scale
    from viewer import build_viewer
    source=args.input.resolve()
    need(source.is_file() and source.suffix.lower() in (".step",".stp"),"需要一个 STEP 文件")
    ident=code(args.id or source.stem)
    title=string(args.title)
    before=native.checksum(source)
    shape,components=read_step(source)
    info=measure(shape)
    w,h,t=info["span_mm"]
    scale=args.scale or fit_scale(w,h,t)
    s=Sheet({"revision":"","standards":[],"demo":False},ident,title,scale,
            notes=["由 STEP 投影，尺寸仅示外形范围。","请按设计文件补充特征尺寸、公差及技术要求。"])
    out=fresh(args.out or Path(ident+"-投影"))
    print(out,flush=True)
    models=out/"三维模型"
    models.mkdir()
    target=models/(ident+".step")
    shutil.copyfile(source,target)
    need(native.checksum(target)==before,"STEP 副本不完整")
    info["step_components"]=components
    info.update(mesh(shape,models/(ident+".stl"),info["volume_mm3"],info["solids"]>1))
    part=dict(id=ident,type="imported",name=title,color="#6598b4",volume=info["volume_mm3"],
              width=w,height=h,length=t,bore=0,holes=[],source={},scale=scale)
    plan=dict(project=ident,title=title,revision="",demo=False,items=[],standards=[],parts=[part])
    build_viewer(plan,models,out/"三维预览.html")
    write(out/"source.json",dict(source=source.name,sha256=before,id=ident,title=title,scale=scale))
    result=dict(project=ident,models={ident:info},sheets={},errors=[],native_status="STEP 投影，不重建原生特征",
                warnings=["STEP 是输入文件的逐字节副本。只投影已有几何，预览按整件展示，不反推特征、材料、配合或隐藏设计意图。"])
    if args.drawings!="off":
        try:
            if cad_script() or args.drawings=="required":
                general_views(s,shape,bounds(shape),axon=True)
                records=invoke_cad(out,dict(jobs=[s.output()]))
                row=records[0]
                need(not row.get("error"),row.get("error"))
                pg=row["pages"][0]
                result["sheets"][ident]=dict(paper=pg["paper"],scale=scale,page_mm=pg["page_mm"],
                                             dimensions=row["cad"]["measurements"],warnings=row["warnings"])
            else:
                result["warnings"].append("未配置 AutoCAD，未输出二维投影")
        except ERRORS as exc:
            result["errors"].append("投影失败，"+str(exc))
    need(native.checksum(source)==before,"源图发生变化，请复核")
    update(out,plan,result)
    for message in result["errors"]:
        print(message,file=sys.stderr)
    return int(bool(result["errors"]))


def cli():
    parser=argparse.ArgumentParser(description="SOLIDWORKS 建模、批量出图及交换模型验证")
    subs=parser.add_subparsers(dest="command",required=True)
    for cmd in ("doctor","setup","check","check-api","build","inspect","export","from-step"):
        p=subs.add_parser(cmd)
        if cmd not in ("doctor","setup"):
            p.add_argument("input",type=Path)
        if cmd in ("doctor","build","export","check-api"):
            p.add_argument("--interop",type=Path,help="SOLIDWORKS 的 api/redist 目录")
        if cmd in ("build","export","from-step"):
            p.add_argument("-o","--out",type=Path)
        if cmd=="from-step":
            p.add_argument("--scale",help="可选的图纸主比例，例如 1:2")
            p.add_argument("--id",help="图号，默认为 STEP 文件名")
            p.add_argument("--title",default="外形参考图")
            p.add_argument("--drawings",choices=("auto","required","off"),default="auto")
        if cmd in ("build","export"):
            p.add_argument("--bom-template",type=Path,help="原生装配工程图的顶层 BOM 样板 .sldbomtbt")
            p.add_argument("--simple-sketch",action="store_true",help="跳过原生草图自动约束和尺寸导入")
            for d in ("part","assembly","drawing"):
                p.add_argument("--"+d+"-template",type=Path)
        if cmd=="build":
            p.add_argument("--excel",action="store_true",help="在交换模型 BOM 回读成功后自动写入 Excel")
            p.add_argument("--mode",choices=("auto","native","neutral","both"),default="auto")
            p.add_argument("--drawings",choices=("auto","required","off"),default="auto",
                           help="是否运行 AutoCAD 配套图纸流程")
            p.add_argument("--only-native",action="store_true",help="与 --mode native 同用，仅存原生格式")
        if cmd=="export":
            p.add_argument("--iges",action="store_true",help="另外导出 IGES")
            p.add_argument("--flat",action="store_true",help="单体钣金零件，独立输出切割与折弯参考 DXF")
            p.add_argument("--projection",choices=("first","third"),default="first")
            p.add_argument("--make-drawing",action="store_true",help="为已有零件或装配另建三视图草稿")
            p.add_argument("--configuration",default="")
    args=parser.parse_args()
    if args.command=="doctor":
        doctor(args)
        return 0
    if args.command=="setup":
        prepare()
        return 0
    if args.command in ("build","inspect","from-step","export") and not importlib.util.find_spec("OCP"):
        exe=environment()
        if exe and not os.environ.get("_SW_CAD_RELAUNCHED"):
            return subprocess.run([str(exe),"-B",str(Path(__file__).resolve()),*sys.argv[1:]],
                                  env={**os.environ,"_SW_CAD_RELAUNCHED":"1","PYTHONUTF8":"1"}).returncode
    if args.command=="export":
        return batch(args)
    if args.command=="from-step":
        return from_step(args)
    if args.command=="inspect":
        from solids import read_step,read_iges,measure,body_props,real_cylinders
        suffix=args.input.suffix.lower()
        need(args.input.is_file() and suffix in (".step",".stp",".igs",".iges"),"请选择 STEP 或 IGES 文件")
        solid,children=read_step(args.input.resolve()) if suffix in (".step",".stp") else (read_iges(args.input.resolve()),None)
        print(json.dumps(dict(**measure(solid),**body_props(solid),cylinders_xy_d=real_cylinders(solid),step_components=children),indent=2))
        return 0
    raw=load(args.input)
    plan=normalize(raw)
    if args.command=="check":
        print(json.dumps(plan,ensure_ascii=False,indent=2))
        return 0
    if args.command=="check-api":
        print(native.invoke(plan,None,args.interop,validate=True))
        return 0
    return build(args,raw,plan)


if __name__=="__main__":
    try:
        sys.exit(cli())
    except ERRORS as ex:
        print(type(ex).__name__,str(ex),file=sys.stderr)
        sys.exit(1)
