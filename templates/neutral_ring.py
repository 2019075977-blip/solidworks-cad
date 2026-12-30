"""Reviewed test payload. Analytic annulus in mm, STEP independently reopened by the runner."""
from pathlib import Path
import os
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.STEPControl import STEPControl_Writer,STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
path=Path(os.environ["CAD_OUT"])/"ring.step"
if path.exists():
    raise FileExistsError(path)
a=BRepPrimAPI_MakeCylinder(30,8).Shape()
b=BRepPrimAPI_MakeCylinder(10,8).Shape()
result=BRepAlgoAPI_Cut(a,b)
if not result.IsDone():
    raise RuntimeError("Boolean cut failed")
writer=STEPControl_Writer()
if writer.Transfer(result.Shape(),STEPControl_AsIs)!=IFSelect_RetDone or writer.Write(str(path))!=IFSelect_RetDone:
    raise RuntimeError("STEP export failed")
