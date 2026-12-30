"""One-shot, human-gated API jobs. This is an approval barrier, not a sandbox."""
import argparse
import ctypes
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
CAD=(HERE/"cad.py").is_file()
ALLOWED={"python":".py","csharp":".cs"}
if CAD:
    ALLOWED["acad-script"]=".scr"
else:
    ALLOWED["sw-csharp"]=".cs"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as stream:
        for block in iter(lambda:stream.read(1<<20),b""):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"),parse_constant=lambda x:fail(x))


def fail(msg):
    raise ValueError(msg)


def write_new(path,data):
    with path.open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)


def leaf(name):
    require(isinstance(name,str) and re.fullmatch(r"[\w.-][\w .-]{0,110}",name)
            and name.strip(". ")==name and not re.match(r"(?i)^(con|nul|aux|prn|lpt\d|com\d)(\.|$)",name),
            "只允许安全的文件名，不能带路径")
    return name


def plain_source(name,base):
    p=(base/name).absolute()
    require(p.is_file() and not p.is_symlink() and not getattr(p,"is_junction",lambda:False)(),"输入必须为普通文件")
    return p.resolve(strict=True)


def prepare(request,destination):
    data=load(request)
    keys={"purpose","impact","engine","code","inputs","expect","timeout"}
    require(set(data)<=keys and keys-{"timeout"}<=set(data),"任务字段不全或存在额外参数")
    for key in ("purpose","impact"):
        val=data[key]
        require(isinstance(val,str) and 5<=len(val.strip())<=1200 and all(ord(c)>=32 for c in val),f"请写清 {key}")
    require(data["engine"] in ALLOWED,"不接受未登记的启动器")
    timeout=data.get("timeout",180)
    require(type(timeout) is int and 10<=timeout<=1800,"超时范围 10 到 1800 秒")
    code=plain_source(data["code"],request.parent)
    require(code.suffix.lower()==ALLOWED[data["engine"]] and code.stat().st_size<=200000,"载荷类型或大小无效")
    body=code.read_text(encoding="utf-8-sig")
    require(body.strip() and "\x00" not in body,"请提供可审阅的 UTF-8 代码")
    require(isinstance(data["inputs"],list) and isinstance(data["expect"],dict) and data["expect"],"必须明确预期输出和数值")
    inputs=[plain_source(x,request.parent) for x in data["inputs"]]
    require(len({leaf(p.name).casefold() for p in inputs})==len(inputs),"输入同名，请先整理引用")
    allowed={".dxf",".dwg",".pdf"} if CAD else {".step",".stp",".igs",".iges",".stl",".sldprt",".slddrw",".sldasm",".pdf"}
    for filename,spec in data["expect"].items():
        ext=Path(leaf(filename)).suffix.lower()
        require(isinstance(spec,dict) and ext in allowed and spec,"输出格式或断言无效")
        if ext in (".dwg",".dxf"):
            require(spec.get("counts") and "dimensions" in spec,"CAD 输出必须列出关键图元数量和完整尺寸数组")
        elif ext==".pdf":
            require(set(spec)=={"pages","size_mm"} and spec["pages"]>=1 and len(spec["size_mm"])==2,"必须给出 PDF 页数与纸张")
        elif ext==".slddrw":
            require(set(spec)=={"sheets","views","dimensions"},"要求图纸数、视图数和显示尺寸数")
        elif ext==".stl":
            require(set(spec)=={"volume_mm3"} and spec["volume_mm3"]>0,"需给出 STL 体积")
        elif ext in (".sldprt",".sldasm"):
            require(set(spec)=={"count","volume_mm3","mass_kg"},"原生模型需给出实体或实例数、体积与按实际材料计算的质量")
        else:
            require({"solids","volume_mm3","span_mm"}<=set(spec)<=
                    {"solids","volume_mm3","span_mm","axes","density_kg_m3","mass_kg"} and len(spec["span_mm"])==3,
                    "交换体需实体数量、体积和三向包围尺寸")
            require(("mass_kg" in spec)==("density_kg_m3" in spec),"质量、密度应成对提供")
    require(len({x.casefold() for x in data["expect"]})==len(data["expect"]),"重复输出名")
    if data["engine"]=="acad-script":
        require(len(inputs)==1 and inputs[0].suffix.lower() in (".dwg",".dxf"),"SCR 需要一份源图")
    destination.mkdir(parents=True,exist_ok=False)
    root=destination.resolve()
    for folder in ("backup","work","out"):
        (root/folder).mkdir()
    records=[]
    for p in inputs:
        h=digest(p)
        for folder in ("backup","work"):
            dst=root/folder/p.name
            shutil.copyfile(p,dst)
            require(digest(dst)==h,"备份或副本校验不一致")
        records.append({"source":str(p),"name":p.name,"sha256":h})
    payload=root/("review"+code.suffix.lower())
    shutil.copyfile(code,payload)
    manifest=dict(schema=1,platform="CAD" if CAD else "SW",root=str(root),created=time.time(),
                  engine=data["engine"],purpose=data["purpose"],impact=data["impact"],inputs=records,
                  code=payload.name,sha256=digest(payload),expect=data["expect"],timeout=timeout)
    write_new(root/"plan.json",manifest)
    print("已保存备份和副本，尚未执行。计划摘要",digest(root/"plan.json"))
    print(data["purpose"],data["impact"])
    return manifest


def validate(root):
    plan=root/"plan.json"
    data=load(plan)
    require(root.is_dir() and not root.is_symlink() and Path(data["root"])==root and
            data["platform"]==("CAD" if CAD else "SW"),"任务路径或平台不匹配")
    require(not (root/"attempt.json").exists() and not (root/"result.json").exists(),"一次性计划已消费，先看状态和副本，禁止重放")
    require(0<=time.time()-data["created"]<=1800,"审阅计划已过期，请回读现状并重新拟定")
    require(data["engine"] in ALLOWED and data["code"]=="review"+ALLOWED[data["engine"]],"载荷名不符")
    require(data["sha256"]==digest(root/data["code"]),"代码摘要改变")
    for sub in ("backup","work","out"):
        p=root/sub
        require(p.is_dir() and p.resolve()==p,"目录重定向")
    require(not any((root/"out").iterdir()),"输出目录不为空")
    for path in data["expect"]:
        leaf(path)
    require({p.name for p in (root/"work").iterdir()}=={i["name"] for i in data["inputs"]},"额外工作文件")
    for i in data["inputs"]:
        for f in (Path(i["source"]),root/"work"/leaf(i["name"]),root/"backup"/leaf(i["name"])):
            require(not f.is_symlink() and f.resolve()==f and digest(f)==i["sha256"],"输入、备份或副本已改变")
    return data


def human(root,data):
    # No argument, file, stdin or environment switch can stand in for this click.
    import tkinter as tk
    import tkinter.scrolledtext as st
    gui=tk.Tk()
    gui.title("一次性 CAD API 审批   |   默认拒绝")
    gui.geometry("880x730")
    gui.minsize(600,470)
    result=[False]
    reviewed=tk.BooleanVar(value=False)
    header=("执行目的　"+data["purpose"]+"\n影响与风险　"+data["impact"]+
            "\n完整代码可使用当前账号权限。这不是安全沙箱。不要批准不明程序。\n"+
            "计划摘要　"+digest(root/"plan.json")+"\n代码摘要　"+data["sha256"])
    tk.Label(gui,text=header,wraplength=845,justify="left",anchor="w",padx=15,pady=12).pack(fill="x")
    bar=tk.Frame(gui)
    bar.pack(side="bottom",fill="x",padx=12,pady=12)
    tk.Checkbutton(bar,text="我已核对代码、备份、输出和副作用",variable=reviewed).pack(side="left")
    def approve():
        if reviewed.get():
            result[0]=True
            gui.destroy()
    tk.Button(bar,text="批准本次执行",command=approve).pack(side="right")
    tk.Button(bar,text="拒绝",command=gui.destroy).pack(side="right",padx=10)
    gui.bind("<Escape>",lambda e:gui.destroy())
    text=st.ScrolledText(gui,wrap="word",font=("Consolas",10))
    text.pack(fill="both",expand=True,padx=12)
    text.insert("end",json.dumps(data,ensure_ascii=False,indent=2)+"\n\n"+(root/data["code"]).read_text(encoding="utf-8-sig"))
    text.config(state="disabled")
    gui.after(600000,gui.destroy)
    gui.mainloop()
    return result[0]


def inspect_output(path,spec,root):
    require(path.resolve()==path and path.is_file() and path.stat().st_size>0,"无有效输出或文件为链接")
    ext=path.suffix.lower()
    if ext==".pdf":
        import pypdf
        pdf=pypdf.PdfReader(str(path))
        require(len(pdf.pages)==spec["pages"],"PDF 页数不符")
        for page in pdf.pages:
            size=[float(x)*25.4/72 for x in (page.mediabox.width,page.mediabox.height)]
            if page.rotation%180:
                size.reverse()
            require(all(abs(a-b)<.55 for a,b in zip(size,spec["size_mm"])) and
                    page.get_contents() and page.get_contents().get_data().strip(),"纸面或内容流异常")
        return {"pages":len(pdf.pages),"page_mm":size,"visual_review_required":True}
    if ext in (".dwg",".dxf") and CAD:
        from verify_dxf import verify
        if ext==".dxf":
            return verify(path,spec)
        import engine
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            cp=engine.copy_input(path,Path(tmp))
            engine.run(engine.autocad(),cp,engine.save("2018",False),"zh-CN",120,root/(path.name+".readback.log"))
            return verify(cp.parent/"result.dxf",spec)
    if ext in (".sldprt",".sldasm",".slddrw") and not CAD:
        from sw_probe import measure_native
        got=measure_native(path)
        for key,v in spec.items():
            require(math.isclose(got[key],v,rel_tol=1e-6,abs_tol=1e-7),f"原生回读不符 {key}")
        return got
    if not CAD and ext in (".step",".stp",".igs",".iges",".stl"):
        from solids import read_step,read_iges,measure,real_cylinders,body_props,audit_stl
        if ext==".stl":
            result=audit_stl(path,spec["volume_mm3"])
            require(result["nonmanifold_edges"]==0,"非闭合网格")
            return result
        body=read_step(path)[0] if ext in (".step",".stp") else read_iges(path)
        result=measure(body,spec["volume_mm3"],spec["solids"])
        result.update(body_props(body,spec.get("density_kg_m3")))
        require(len(spec["span_mm"])==3 and all(abs(a-b)<1e-5 for a,b in zip(result["span_mm"],spec["span_mm"])),"外形不符")
        if "mass_kg" in spec:
            require(abs(result["mass_kg"]-spec["mass_kg"])<=1e-6,"质量不符")
        pool=real_cylinders(body)
        for axis in spec.get("axes",[]):
            hit=next((r for r in pool if len(axis)==3 and math.dist(r,axis)<1e-5),None)
            require(hit is not None,f"缺少轴向圆柱 {axis}")
            pool.remove(hit)
        return result
    raise ValueError("没有该格式的独立验收器，不执行交付")


def inventory(root,data):
    snapshot={}
    for sub in ("backup","work","out"):
        d=root/sub
        if d.is_dir() and d.resolve()==d:
            for p in d.iterdir():
                if p.is_file() and p.resolve()==p:
                    snapshot[sub+"/"+p.name]=dict(bytes=p.stat().st_size,sha256=digest(p))
    for i in data["inputs"]:
        src=Path(i["source"])
        snapshot["source/"+i["name"]]=dict(unchanged=src.is_file() and digest(src)==i["sha256"])
    return snapshot


def launch(root,data):
    payload=root/data["code"]
    work=root/"work"
    output=root/"out"
    env={**os.environ,"CAD_WORK":str(work),"CAD_OUT":str(output),"PYTHONUTF8":"1"}
    def child(cmd,log):
        with (root/log).open("xb") as f:
            status=subprocess.run(cmd,cwd=work,stdout=f,stderr=subprocess.STDOUT,env=env,timeout=data["timeout"],shell=False)
        require(status.returncode==0,f"子进程返回 {status.returncode}，请查 {log}")
    if data["engine"]=="python":
        child([sys.executable,"-I","-B",str(payload)],"payload.log")
    elif data["engine"]=="acad-script":
        import engine
        doc=work/data["inputs"][0]["name"]
        lines=payload.read_text(encoding="utf-8-sig").splitlines()
        require(not any(s.strip().lower() in {"quit","_quit","_.quit"} for s in lines),"退出由控制台驱动负责")
        engine.run(engine.autocad(),doc,lines,"zh-CN",data["timeout"],root/"payload.log")
    else:
        fx=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319"
        exe=root/"payload.exe"
        refs=[]
        if data["engine"]=="sw-csharp":
            import native
            config=native.detect()
            require(config["ready"],"本机无 SOLIDWORKS")
            for dll in native.REFS:
                shutil.copyfile(Path(config["interop"])/dll,root/dll)
                refs.append("/r:"+str(root/dll))
        if (fx/"netstandard.dll").is_file():
            refs.append("/r:"+str(fx/"netstandard.dll"))
        child([str(fx/"csc.exe"),"/nologo","/platform:x64","/codepage:65001","/out:"+str(exe),*refs,str(payload)],"compiler.log")
        child([str(exe)],"payload.log")


def execute(root):
    root=root.resolve(strict=True)
    data=validate(root)
    original=digest(root/"plan.json")
    answer=human(root,data)
    require(original==digest(root/"plan.json") and data==validate(root),"审阅期间发生改变")
    write_new(root/"attempt.json",dict(time=dt.datetime.now().astimezone().isoformat(),
              approved=answer,plan_sha256=original,code_sha256=data["sha256"]))
    result=dict(status="DENIED" if not answer else "FAILED",checks={})
    try:
        if answer:
            require(digest(root/data["code"])==data["sha256"],"代码已变动")
            launch(root,data)
            require({f.name for f in (root/"out").iterdir()}==set(data["expect"]),"输出多于或少于批准清单")
            for file,spec in data["expect"].items():
                result["checks"][file]=inspect_output(root/"out"/leaf(file),spec,root)
            result["status"]="VERIFIED_FIELDS_ONLY"
    except Exception as e:
        result["error"]=str(e)
    finally:
        try:
            result["snapshot"]=inventory(root,data)
            for i in data["inputs"]:
                require(result["snapshot"]["source/"+i["name"]]["unchanged"],"源图改变")
                require(result["snapshot"]["backup/"+i["name"]]["sha256"]==i["sha256"],"备份改变")
        except Exception as e:
            result["status"]="FAILED"
            result["inventory_error"]=str(e)
        write_new(root/"result.json",result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="VERIFIED_FIELDS_ONLY" else 2


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="人工审阅并一次性执行扩展代码。不能当作安全沙箱。")
    sub=parser.add_subparsers(dest="action",required=True)
    plan=sub.add_parser("plan")
    plan.add_argument("request",type=Path)
    plan.add_argument("folder",type=Path)
    for mode in ("review","status"):
        sub.add_parser(mode).add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.action=="plan":
        prepare(args.request.resolve(strict=True),args.folder)
    elif args.action=="status":
        path=args.folder.resolve(strict=True)
        metadata=load(path/"plan.json")
        print(json.dumps(dict(attempted=(path/"attempt.json").exists(),current=inventory(path,metadata),
                   previous=load(path/"result.json") if (path/"result.json").exists() else None),ensure_ascii=False,indent=2))
    else:
        sys.exit(execute(args.folder))
