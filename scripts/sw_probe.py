"""Independent, read-only COM inspection of an existing SOLIDWORKS output."""
from pathlib import Path
import json, os, subprocess, sys, hashlib


def prop(obj,key,*args):
    field=getattr(obj,key)
    return field(*args) if callable(field) else field


def measure_native(path):
    path=Path(path).resolve(strict=True)
    kind={".sldprt":1,".sldasm":2,".slddrw":3}[path.suffix.lower()]
    if os.name!="nt":
        raise RuntimeError("需要 Windows 桌面版 SOLIDWORKS")
    import pythoncom,win32com.client as wc
    from ctypes import wintypes
    from native import checksum
    original=checksum(path)
    # Do not take over an existing interactive process.
    import csv
    before={int(r[1]) for r in csv.reader(subprocess.check_output(
        [str(Path(os.environ["WINDIR"])/"System32/tasklist.exe"),"/fi","imagename eq SLDWORKS.exe","/fo","csv","/nh"]
        ).decode("mbcs","replace").splitlines()) if len(r)>1 and r[1].isdigit()}
    pythoncom.CoInitialize()
    owned=False
    try:
        app=wc.DispatchEx("SldWorks.Application")
        if prop(app,"GetProcessID") in before or prop(app,"GetDocumentCount")!=0:
            raise RuntimeError("未获得独立空会话")
        owned=True
        err=wc.VARIANT(pythoncom.VT_BYREF|pythoncom.VT_I4,0)
        warn=wc.VARIANT(pythoncom.VT_BYREF|pythoncom.VT_I4,0)
        doc=app.OpenDoc6(str(path),kind,3,"",err,warn)
        if not doc or err.value or warn.value & ~2:
            raise RuntimeError(f"读入失败 errors={err.value} warnings={warn.value}")
        if Path(prop(doc,"GetPathName")).resolve()!=path or not doc.ForceRebuild3(False):
            raise RuntimeError("当前文档错误或重建失败")
        if kind==3:
            sheets=prop(doc,"GetSheetNames")
            results={"sheets":len(sheets),"views":0,"dimensions":0,"measurements_si":[],"view_boxes_m":[]}
            for sheet in sheets:
                if not doc.ActivateSheet(sheet):
                    raise RuntimeError("激活图纸失败")
                first=prop(doc,"GetFirstView")
                view=prop(first,"GetNextView") if first else None
                while view:
                    results["views"]+=1
                    results["view_boxes_m"].append(list(prop(view,"GetOutline")))
                    dd=prop(view,"GetFirstDisplayDimension5")
                    while dd:
                        if prop(dd,"GetOverride"):
                            raise ValueError("原生工程图包含覆盖的尺寸")
                        dim=dd.GetDimension2(0)
                        if not dim:
                            raise ValueError("标注悬空")
                        results["dimensions"]+=1
                        results["measurements_si"].append(prop(dim,"SystemValue"))
                        dd=prop(dd,"GetNext5")
                    view=prop(view,"GetNextView")
        else:
            bodies=doc.GetBodies2(0,False) if kind==1 else doc.GetComponents(True)
            mp=prop(prop(doc,"Extension"),"CreateMassProperty")
            mp.UseSystemUnits=True
            results=dict(count=len(bodies or []),volume_mm3=prop(mp,"Volume")*1e9,
                         mass_kg=prop(mp,"Mass"),density_kg_m3=prop(mp,"Density"),
                         center_m=list(prop(mp,"CenterOfMass")))
            if kind==2:
                results["placements"]=[list(prop(prop(c,"Transform2"),"ArrayData")) for c in bodies]
            if results["count"]<1 or results["volume_mm3"]<=0:
                raise ValueError("没有可用实体")
        return results
    finally:
        try:
            if owned and not app.Visible:
                prop(app,"ExitApp")
        finally:
            pythoncom.CoUninitialize()
        if checksum(path)!=original:
            raise RuntimeError("检查时原文件被更改")


if __name__=="__main__":
    print(json.dumps(measure_native(sys.argv[1]),ensure_ascii=False,indent=2))
