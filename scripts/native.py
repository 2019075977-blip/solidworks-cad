"""Build the typed .NET runner with the local SOLIDWORKS redistributable interop files."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
import sys
import hashlib

from model import need,load,write

REFS=("SolidWorks.Interop.sldworks.dll","SolidWorks.Interop.swconst.dll")
NATIVE={".sldprt",".sldasm",".slddrw"}
HERE=Path(__file__).resolve().parent


def detect(ref_dir=None):
    factory=Path(os.getenv("WINDIR",r"C:\Windows"))/"Microsoft.NET/Framework64/v4.0.30319"
    compiler=factory/"csc.exe"
    program=None
    clsid=None
    if os.name=="nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,r"SldWorks.Application\CLSID") as k:
                clsid=winreg.QueryValue(k,None)
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,"CLSID\\"+clsid+"\\LocalServer32") as k:
                launch=winreg.QueryValue(k,None)
            match=re.search(r'(?i)([A-Z]:\\[^"]*?SLDWORKS\.exe)\b',os.path.expandvars(launch))
            if match and Path(match[1]).is_file():
                program=Path(match[1])
        except OSError:
            pass
    specified=ref_dir or os.getenv("SOLIDWORKS_API")
    options=[Path(specified)] if specified else []
    if program and not specified:
        options+=[program.parent/"api/redist",program.parent/"api/redist/CLR4.0",program.parent]
    refs=next((d for d in options if all((d/f).is_file() for f in REFS)),None)
    return dict(com_registered=bool(clsid),program=str(program) if program else None,
                interop=str(refs.resolve()) if refs else None,csc=str(compiler) if compiler.is_file() else None,
                ready=bool(clsid and refs and compiler.is_file()))


def compile_runner(work,env):
    need(env["csc"],"需要 Windows .NET Framework 4.x 的 64 位 csc.exe")
    need(env["interop"],"找不到 SOLIDWORKS 的 api/redist 接口库，可指定 SOLIDWORKS_API")
    exe=work/"Native.exe"
    csc=Path(env["csc"])
    refs=["/r:System.Web.Extensions.dll"]
    net=csc.parent/"netstandard.dll"
    if net.exists():
        refs.append("/r:"+str(net))
    for name in REFS:
        shutil.copyfile(Path(env["interop"])/name,work/name)
        refs.append("/r:"+str(work/name))
    proc=subprocess.run([str(csc),"/nologo","/utf8output","/platform:x64","/codepage:65001",
                         *refs,"/out:"+str(exe),str(HERE/"Native.cs")],
                        cwd=work,capture_output=True,timeout=90)
    need(proc.returncode==0 and exe.is_file(),"接口库编译失败 "+(proc.stdout+proc.stderr).decode("utf-8","replace")[:2400])
    return exe


def checksum(path):
    sha=hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda:fp.read(1024*1024),b""):
            sha.update(chunk)
    return sha.hexdigest()


def expected(plan):
    if "source" in plan:
        source=Path(plan["source"])
        ident=source.stem
        models=[] if source.suffix.lower()==".slddrw" else [(ident,source.suffix.lower())]
        drawings=[ident] if not models or plan.get("make_drawing") else []
    else:
        models=[(p["id"],".sldprt") for p in plan["parts"]]
        if plan["items"]:
            models.append((plan["project"],".sldasm"))
        drawings=[key for key,_ in models]
    return models,drawings


def verify(results,dest,plan):
    need(results.get("success") and results["options_restored"],"原生任务未完成 "+str(results.get("error")))
    models,drawings=expected(plan)
    files={x.lower() for x in results["files"]}
    if plan.get("flat"):
        from flat_check import inspect_flat
        base=Path(plan["source"]).stem
        results["flat_report"]=inspect_flat(dest/(base+"-CUT.dxf"),dest/(base+"-BEND-REFERENCE.dxf"))
        return
    for ident,kind in models:
        if kind==".sldasm":
            rows=load(dest/(ident+"-native-bom.json"))
            need(rows and all(r["quantity"]>0 and r["part"] for r in rows),"原生 BOM 为空或数量异常")
            results["native_bom"]=rows
            if "source" not in plan:
                from collections import Counter
                counts=Counter()
                for r in rows:
                    counts[Path(r["part"]).stem]+=r["quantity"]
                need(counts==Counter(i["part"] for i in plan["items"]),"原生 BOM 数量与任务不符")
        if "source" not in plan:
            need(ident.lower()+kind in files,f"缺少原生模型 {ident}")
        if not plan.get("only_native"):
            need({ident.lower()+".step",ident.lower()+".stl"}<=files,f"缺少 STEP 或 STL {ident}")
            if plan.get("iges"):
                need(ident.lower()+".igs" in files,"缺少 IGES "+ident)
    for ident in drawings:
        if "source" not in plan or plan.get("make_drawing"):
            need(ident.lower()+".slddrw" in files,f"缺少原生工程图 {ident}")
        if not plan.get("only_native"):
            need(ident.lower()+".pdf" in files,f"缺少 PDF {ident}")
    if drawings and not plan.get("only_native"):
        pages=results["pdf_pages"]
        need(pages>=len(drawings) and all(sum(x.endswith(ext) for x in files)==pages for ext in (".dxf",".dwg")),
             "DWG 或 DXF 张数与工程图页数不同")
    read_pages=0
    info=shutil.which("pdfinfo")
    if not info:
        bundled=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdfinfo.exe"
        info=str(bundled) if bundled.is_file() else None
    for leaf in results["files"]:
        p=dest/leaf
        need(p.is_file() and p.stat().st_size>64, f"文件缺失或空白 {leaf}")
        ext=p.suffix.lower()
        with p.open("rb") as f:
            head=f.read(96)
        if ext in NATIVE:
            need(head.startswith(bytes.fromhex("D0CF11E0A1B11AE1")),f"原生文件头异常 {leaf}")
        elif ext==".step":
            need(b"ISO-10303-21" in head,f"STEP 文件头异常 {leaf}")
            from solids import read_step,measure,audit_stl
            original=next((q for q in plan.get("parts",[]) if q["id"]==p.stem),None)
            expected_volume=original["volume"] if original else plan.get("assembly_volume") or None
            step_data=measure(read_step(p)[0],expected_volume)
            step_data["mesh"]=audit_stl(p.with_suffix(".stl"),step_data["volume_mm3"])
            if original:
                need(step_data["mesh"]["nonmanifold_edges"]==0,"零件 STL 不是闭合流形")
            results.setdefault("exchange",{})[leaf]=step_data
        elif ext==".igs":
            from solids import read_iges,measure
            original=next((q for q in plan.get("parts",[]) if q["id"]==p.stem),None)
            expected_volume=original["volume"] if original else plan.get("assembly_volume") or None
            results.setdefault("exchange",{})[leaf]=measure(read_iges(p),expected_volume)
        elif ext==".stl":
            need(len(head)>=84 and int.from_bytes(head[80:84],"little")>0 and
                 84+50*int.from_bytes(head[80:84],"little")==p.stat().st_size,f"STL 长度与三角数不符 {leaf}")
        elif ext==".dwg":
            need(head.startswith(b"AC10"),f"DWG 文件头异常 {leaf}")
        elif ext==".dxf":
            with p.open("rb") as f:
                need(b"SECTION" in f.read(4096) or head.startswith(b"AutoCAD Binary DXF"),f"DXF 文件头异常 {leaf}")
        elif ext==".pdf":
            need(head.startswith(b"%PDF-"),f"PDF 文件头异常 {leaf}")
            if info:
                r=subprocess.run([info,str(p)],capture_output=True,timeout=60)
                n=re.search(rb"Pages:\s*(\d+)",r.stdout)
                need(r.returncode==0 and n,f"无法读取 PDF {leaf}")
                read_pages+=int(n[1])
    if info:
        need(read_pages==results["pdf_pages"],"PDF 总页数与工程图不符")
    elif results["pdf_pages"]:
        raise ValueError("缺少 pdfinfo，PDF 页数未回读")
    if drawings and not plan.get("only_native"):
        from sw import cad_script
        helper=cad_script()
        need(helper is not None,"DWG 需用独立 AutoCAD 实例验收，未找到 autocad-skill")
        import subprocess as sp
        for x in results["files"]:
            p=dest/x
            if p.suffix.lower() not in (".dwg",".dxf"):
                continue
            audit=dest/("readback-"+x)
            proc=sp.run([sys.executable,"-B",str(helper),"inspect",str(p),"--strict-dimensions",
                         "-o",str(audit)],capture_output=True)
            need(proc.returncode==0 and (audit/"inspect.json").is_file(),"二维回读失败 "+x)
            actual=load(audit/"inspect.json")
            need(actual["entities"] and not actual["literal_dimensions"] and
                 "verified_layout_dimensions" in actual,"无实体、尺寸覆盖或缺少各布局严格回读 "+x)
            results.setdefault("drawing_checks",{})[x]=actual


def invoke(plan,dest,ref_dir=None,validate=False):
    env=detect(ref_dir)
    if not validate:
        need(env["ready"],"本机没有可用的 SOLIDWORKS COM 注册、接口库或编译器。未生成原生文件")
    source=Path(plan["source"]) if "source" in plan else None
    before=checksum(source) if source else None
    with tempfile.TemporaryDirectory(prefix="sw-run-") as tmp:
        temp=Path(tmp)
        exe=compile_runner(temp,env)
        request=temp/"request.json"
        write(request,plan)
        args=[str(exe),"validate" if validate else "run",str(request)]
        if not validate:
            need(dest and not dest.exists(),"原生输出目录已存在")
            args.append(str(dest.resolve()))
        # Do not kill a COM host on timeout: doing so may strand application preferences.
        try:
            r=subprocess.run(args,cwd=temp,capture_output=True)
        finally:
            if source:
                need(source.is_file() and checksum(source)==before,"源文件内容发生变化，请停止并查明原因")
        log=(r.stdout+r.stderr).decode("utf-8-sig","replace")
        if validate:
            need(r.returncode==0 and "VALIDATED_WITHOUT_COM" in log,"离线接口检查失败 "+log[-1500:])
            return log
        if dest.is_dir():
            (dest/"native.log").write_text(log,encoding="utf-8")
        report=dest/"native-report.json"
        need(report.is_file(),f"原生程序未返回记录 {log[-1200:]}")
        results=load(report)
        verify(results,dest,plan)
        need(r.returncode==0,"原生程序失败 "+log[-1200:])
        expected_native={x.lower() for x in results["files"] if Path(x).suffix.lower() in NATIVE}
        if expected_native:
            follow=subprocess.run([str(exe),"reopen",str(request),str(dest.resolve())],cwd=temp,capture_output=True)
            (dest/"reopen.log").write_bytes(follow.stdout+follow.stderr)
            recheck=load(dest/"reopen.json")
            names={s[9:].lower() for s in recheck["log"] if s.startswith("REOPENED ")}
            need(follow.returncode==0 and recheck["success"] and names==expected_native,"原生文件重开未通过")
            results["reopened"]=sorted(names)
            results["warnings"]+=recheck["warnings"]
        if before:
            results["source_unchanged"]=True
        write(dest/"verified-native.json",results)
        return results


def configure(plan,args):
    req=dict(plan)
    bom=getattr(args,"bom_template",None)
    if bom:
        need(bom.is_file() and bom.suffix.lower()==".sldbomtbt","BOM 需指定已批准的 .sldbomtbt 文件")
        req["bom_template"]=str(bom.resolve())
    req["templates"]={}
    for kind,ext in (("part",".prtdot"),("assembly",".asmdot"),("drawing",".drwdot")):
        p=getattr(args,kind+"_template",None)
        if p:
            need(p.is_file() and p.suffix.lower()==ext,f"样板文件无效 {p}")
            req["templates"][kind]=str(p.resolve())
    req.update(auto_dimension=not args.simple_sketch,only_native=getattr(args,"only_native",False))
    return req
