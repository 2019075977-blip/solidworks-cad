"""Approved payload to export the working copy part.SLDPRT to STEP."""
from pathlib import Path
import csv,os,subprocess
import pythoncom
from win32com.client import VARIANT,DispatchEx

def read(obj,field):
    item=getattr(obj,field)
    return item() if callable(item) else item

p=Path(os.environ["CAD_WORK"])/"part.SLDPRT"
out=Path(os.environ["CAD_OUT"])/"part.step"
if not p.is_file() or out.exists():
    raise ValueError("Bad source or destination")
rows=subprocess.check_output([str(Path(os.environ["WINDIR"])/"System32/tasklist.exe"),
    "/fi","imagename eq SLDWORKS.exe","/fo","csv","/nh"]).decode("mbcs")
pids={int(row[1]) for row in csv.reader(rows.splitlines()) if len(row)>1 and row[1].isdigit()}
pythoncom.CoInitialize()
owns=False
try:
    sw=DispatchEx("SldWorks.Application")
    if read(sw,"GetProcessID") in pids or read(sw,"GetDocumentCount")!=0:
        raise RuntimeError("Isolated session unavailable")
    owns=True
    e=VARIANT(pythoncom.VT_BYREF|pythoncom.VT_I4,0)
    w=VARIANT(pythoncom.VT_BYREF|pythoncom.VT_I4,0)
    doc=sw.OpenDoc6(str(p),1,3,"",e,w)
    if not doc or e.value or w.value & ~2:
        raise RuntimeError("OpenDoc6 error or missing reference")
    active=sw.ActivateDoc3(p.name,False,1,e)
    if not active or e.value or Path(read(active,"GetPathName")).resolve()!=p.resolve():
        raise RuntimeError("Wrong active document")
    if not doc.ForceRebuild3(False):
        raise RuntimeError("Rebuild failed")
    doc.ClearSelection2(True)
    ext=read(doc,"Extension")
    null=VARIANT(pythoncom.VT_DISPATCH,None)
    if not ext.SaveAs(str(out),0,3,null,e,w) or e.value or w.value:
        raise RuntimeError("SaveAs failed")
finally:
    if owns and not sw.Visible:
        read(sw,"ExitApp")
    pythoncom.CoUninitialize()
