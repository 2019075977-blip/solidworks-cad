"""Exact positive solid geometry and independent STEP/STL read-back checks."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import math
import struct

from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer, STEPCAFControl_Reader
from OCP.StlAPI import StlAPI_Writer
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorGen
from OCP.gp import gp_Pnt,gp_Ax2,gp_Ax1,gp_Dir,gp_Vec,gp_Trsf
from model import need,nice,EPS


def cylinder(dia,length,x=0,y=0,z=0):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1)),dia/2,length).Shape()


def boolean(operation,a,b):
    algo=operation(a,b)
    need(algo.IsDone() and not algo.Shape().IsNull(),"实体布尔运算失败")
    return algo.Shape()


def build_part(p):
    if p["type"]=="plate":
        w,h=p["width"],p["height"]
        solid=BRepPrimAPI_MakeBox(gp_Pnt(-w/2,-h/2,0),w,h,p["length"]).Shape()
    else:
        solid=None
        for seg in p["profiles"]:
            chunk=cylinder(seg["diameter"],seg["length"],z=seg["offset"])
            solid=chunk if solid is None else boolean(BRepAlgoAPI_Fuse,solid,chunk)
    for x,y,d in p["cuts"]:
        solid=boolean(BRepAlgoAPI_Cut,solid,cylinder(d,p["length"]+2,x,y,-1))
    # Booleans may wrap a single solid in a compound. Keep each part one solid.
    bodies=list(solids(solid))
    need(len(bodies)==1,f"{p['id']} 零件不是一个连通实体")
    solid=bodies[0]
    result=measure(solid,p["volume"],1)
    wanted=[p["width"],p["height"],p["length"]]
    need(close_box(result["span_mm"],wanted),f"{p['id']} 三维外形与尺寸不符")
    return solid


def transform(item):
    t=gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,0,1)), math.radians(item["angle"]))
    t.SetTranslationPart(gp_Vec(*item["xyz"]))
    return TopLoc_Location(t)


def solids(shape):
    exp=TopExp_Explorer(shape,TopAbs_SOLID)
    while exp.More():
        yield exp.Current()
        exp.Next()


def bounds(shape):
    box=Bnd_Box()
    BRepBndLib.AddOptimal_s(shape,box,False,False)
    return box.Get()


def close_box(a,b):
    return all(math.isclose(i,j,rel_tol=1e-8,abs_tol=2e-5) for i,j in zip(a,b))


def volume(shape):
    prop=GProp_GProps()
    BRepGProp.VolumeProperties_s(shape,prop)
    return prop.Mass()


def measure(s,expected=None,count=None):
    need(not s.IsNull() and BRepCheck_Analyzer(s).IsValid(),"边界表示拓扑无效")
    num=sum(1 for _ in solids(s))
    need(num and (count is None or count==num),f"实体数量 {num}，预期 {count}")
    box=bounds(s)
    v=volume(s)
    need(v>EPS and (expected is None or math.isclose(v,expected,rel_tol=1e-7,abs_tol=1e-5)),
         f"体积校核失败，计算值 {v}，应为 {expected} mm³")
    return dict(solids=num,volume_mm3=round(v,6),box_mm=[round(x,6) for x in box],
                span_mm=[round(box[j+3]-box[j],6) for j in range(3)])


def clash_test(items,part_shapes):
    shapes=[part_shapes[i["part"]].Moved(transform(i)) for i in items]
    boxes=[bounds(s) for s in shapes]
    checks=0
    collisions=[]
    for i,j in combinations(range(len(items)),2):
        a,b=boxes[i],boxes[j]
        if any(min(a[k+3],b[k+3])-max(a[k],b[k])<=1e-7 for k in range(3)):
            continue
        checks+=1
        common=boolean(BRepAlgoAPI_Common,shapes[i],shapes[j])
        shared=sum(abs(volume(s)) for s in solids(common))
        if shared>1e-6:
            collisions.append(f"{items[i]['tag']} 与 {items[j]['tag']} 交叠 {nice(shared)} mm³")
    stats=dict(total_pairs=len(items)*(len(items)-1)//2,boolean_pairs=checks,interferences=len(collisions))
    if collisions:
        err=ValueError("装配干涉，"+"，".join(collisions[:12]))
        err.collision=dict(**stats,details=collisions)
        raise err
    return stats


def name(label,value):
    TDataStd_Name.Set_s(label,TCollection_ExtendedString(value,True))


def xde(title,pieces,items):
    doc=TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    root=tool.NewShape() if items else None
    labels={}
    for ident,(part,solid) in pieces.items():
        label=tool.AddShape(solid,False)
        labels[ident]=label
        name(label,ident+" "+part["name"])
        col=[int(part["color"][off:off+2],16)/255 for off in (1,3,5)]
        colors.SetColor(label,Quantity_Color(*col,Quantity_TOC_RGB),XCAFDoc_ColorGen)
    if items:
        name(root,title)
        for item in items:
            child=tool.AddComponent(root,labels[item["part"]],transform(item))
            name(child,item["tag"])
        tool.UpdateAssemblies()
    else:
        root=next(iter(labels.values()))
    return doc,tool.GetShape_s(root)


def read_step(path):
    reader=STEPCAFControl_Reader()
    doc=TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    need(reader.ReadFile(str(path))==IFSelect_RetDone,f"无法读入 STEP {path}")
    need(reader.Transfer(doc),"STEP 转换失败")
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots=TDF_LabelSequence()
    st.GetFreeShapes(roots)
    need(roots.Length()==1,f"STEP 包含 {roots.Length()} 个顶层定义，需要单一根装配或零件")
    label=roots.Value(1)
    children=TDF_LabelSequence()
    st.GetComponents_s(label,children,False)
    return st.GetShape_s(label),children.Length()


def step(doc,original,path,expected,n,assembly):
    writer=STEPCAFControl_Writer()
    writer.SetNameMode(True)
    writer.SetColorMode(True)
    need(writer.Transfer(doc),"不能将装配文档转换为 STEP")
    need(writer.Write(str(path))==IFSelect_RetDone and path.is_file(),"STEP 文件写出失败")
    body,child_count=read_step(path)
    info=measure(body,expected,n)
    need(close_box(bounds(original),bounds(body)),"STEP 重读后包围盒改变")
    need(child_count==(n if assembly else 0),f"STEP 子件层次丢失，读回 {child_count} 个子件")
    # Check actual instances rather than only total assembly volume and size.
    expected_boxes=[(bounds(s),volume(s)) for s in solids(original)]
    for s in solids(body):
        b=bounds(s)
        match=next((i for i,(box,v) in enumerate(expected_boxes) if close_box(b,box)
                    and math.isclose(volume(s),v,rel_tol=1e-7,abs_tol=1e-5)),None)
        need(match is not None,"STEP 回读的零件位置或体积不符")
        expected_boxes.pop(match)
    info.update(step_components=child_count)
    return info


def triangles(path):
    with Path(path).open("rb") as f:
        header=f.read(84)
        need(len(header)==84,"STL 文件头不完整")
        total=struct.unpack_from("<I",header,80)[0]
        need(total and path.stat().st_size==84+50*total,"预期二进制 STL，文件长度或三角片数不符")
        for _ in range(total):
            row=struct.unpack("<12fH",f.read(50))
            yield row[3:6],row[6:9],row[9:12]


def audit_stl(path,expected):
    edges=Counter()
    signs=Counter()
    v6=0
    n=0
    for a,b,c in triangles(path):
        n+=1
        need(all(math.isfinite(x) for x in a+b+c),"STL 包含非有限坐标")
        for p,q in ((a,b),(b,c),(c,a)):
            need(p!=q,"STL 存在退化边")
            key=(p,q) if p<q else (q,p)
            edges[key]+=1
            signs[key]+=1 if p<q else -1
        v6+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))
    mismatch=sum(1 for key,v in edges.items() if v!=2 or signs[key]!=0)
    err=abs(v6/6-expected)/expected
    need(err<.002, f"STL 体积相对偏差 {err:.3%} 超出脚本阈值 0.2%")
    return dict(triangles=n,nonmanifold_edges=mismatch,mesh_volume_mm3=round(v6/6,4),mesh_error_percent=round(err*100,6))


def mesh(shape,path,expected,is_assembly=False):
    tess=BRepMesh_IncrementalMesh(shape,0.02,False,0.075,False)
    need(tess.IsDone(),"三角化失败")
    writer=StlAPI_Writer()
    writer.ASCIIMode=False
    need(writer.Write(shape,str(path)),"写入 STL 失败")
    report=audit_stl(path,expected)
    need(is_assembly or report["nonmanifold_edges"]==0,"零件 STL 含未闭合或重复边")
    return report


def read_iges(path):
    from OCP.IGESControl import IGESControl_Reader
    r=IGESControl_Reader()
    need(r.ReadFile(str(path))==IFSelect_RetDone and r.TransferRoots()>0,"IGES 回读失败")
    return r.OneShape()


def iges(shape,path,expected,n):
    from OCP.IGESControl import IGESControl_Writer
    w=IGESControl_Writer("MM",1)
    need(w.AddShape(shape) and w.Write(str(path)),"写 IGES 失败")
    reread=read_iges(path)
    data=measure(reread,expected,n)
    need(close_box(bounds(shape),bounds(reread)),"IGES 回读包围盒有差异")
    return data


def real_cylinders(shape):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopoDS import TopoDS
    out=[]
    it=TopExp_Explorer(shape,TopAbs_FACE)
    while it.More():
        sf=BRepAdaptor_Surface(TopoDS.Face_s(it.Current()))
        it.Next()
        if sf.GetType()!=GeomAbs_Cylinder:
            continue
        c=sf.Cylinder()
        if abs(c.Axis().Direction().Z())>1-1e-8:
            out.append([round(x,6) for x in (*c.Location().Coord()[:2],2*c.Radius())])
    return out


def verify_positions(shape,pieces,placements):
    from model import coord
    faces=real_cylinders(shape)
    checked=0
    left=list(faces)
    for i in (placements or [dict(part=next(iter(pieces)),angle=0,xyz=[0,0,0])]):
        part=pieces[i["part"]][0]
        for hole in part["cuts"]:
            want=(*coord(i,hole),hole[2])
            index=next((idx for idx,f in enumerate(left) if close_box(f,want)),None)
            need(index is not None,f"STEP 孔轴位置或直径不符 {want}")
            left.pop(index)
            checked+=1
    return dict(cylinders_xy_d=faces,checked_hole_axes=checked)


def body_props(shape,density=None):
    prop=GProp_GProps()
    BRepGProp.VolumeProperties_s(shape,prop)
    center=list(prop.CentreOfMass().Coord())
    area=GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape,area)
    return dict(area_mm2=round(area.Mass(),6),centroid_mm=[round(v,7) for v in center],
                density_kg_m3=density,mass_kg=round(prop.Mass()*density/1e9,10) if density else None)


def build(plan,out):
    parts={p["id"]:p for p in plan["parts"]}
    shapes={key:build_part(p) for key,p in parts.items()}
    items=plan["items"]
    results={}
    pairs=clash_test(items,shapes) if items else None
    def emit(key, title, pieces, placements, v):
        doc,shape=xde(title,pieces,placements)
        result=step(doc,shape,out/(key+".step"),v,len(placements) or 1,bool(placements))
        reopened,_=read_step(out/(key+".step"))
        result.update(verify_positions(reopened,pieces,placements))
        densities={p["density_kg_m3"] for p,sh in pieces.values()}
        result.update(body_props(reopened,next(iter(densities)) if len(densities)==1 else None))
        if placements and None not in densities:
            result["mass_kg"]=round(sum(results[i["part"]]["mass_kg"] for i in placements),9)
        if plan.get("iges"):
            result["iges"]=iges(shape,out/(key+".igs"),v,len(placements) or 1)
        result.update(mesh(shape,out/(key+".stl"),v,bool(placements)))
        results[key]=result
    for key,p in parts.items():
        emit(key,key,{key:(p,shapes[key])},[],p["volume"])
    if items:
        used={p["part"] for p in items}
        emit(plan["project"],plan["project"]+" "+plan["title"],
             {k:(p,shapes[k]) for k,p in parts.items() if k in used},items,plan["assembly_volume"])
    return dict(models=results,collision=pairs)
