"""Package actual part STL meshes in a self-contained, offline inspection page."""
import base64
from collections import defaultdict,Counter
import json
import math
import struct
import shutil
import subprocess
from pathlib import Path
from model import size_text,need,nice


def unit(v):
    d=math.sqrt(sum(i*i for i in v)) or 1
    return tuple(i/d for i in v)


def dot(a,b):
    return sum(i*j for i,j in zip(a,b))


def compact_mesh(path):
    from solids import triangles
    # Weld STL duplicates, smooth the cylinder, preserve the machined shoulder.
    faces=[]
    adjacent=defaultdict(set)
    edges=defaultdict(list)
    for tri in triangles(path):
        a,b,c=tri
        p,q,r=(b[i]-a[i] for i in range(3))
        x,y,z=(c[i]-a[i] for i in range(3))
        normal=tuple(round(t,7) for t in unit((q*z-r*y,r*x-p*z,p*y-q*x)))
        faces.append((tri,normal))
        for i,v in enumerate(tri):
            adjacent[v].add(normal)
            edges[tuple(sorted((v,tri[(i+1)%3])))].append(normal)
    vertices=bytearray()
    indices=bytearray()
    wires=bytearray()
    keys={}
    first={}
    smooth={}
    for tri,n in faces:
        for point in tri:
            key=(point,n)
            if key not in smooth:
                nearby=[a for a in sorted(adjacent[point]) if dot(a,n)>.86]
                v=unit([sum(a[k] for a in nearby) for k in range(3)])
                smooth[key]=tuple(round(t*32767) for t in v)
            token=(point,smooth[key])
            if token not in keys:
                keys[token]=len(keys)
                vertices+=struct.pack("<3f3h",*point,*smooth[key])
                first[point]=keys[token]
            indices+=struct.pack("<I",keys[token])
    for (a,b),normals in edges.items():
        if len(normals)!=2 or dot(*normals)<.86:
            wires+=struct.pack("<II",first[a],first[b])
    return [base64.b64encode(x).decode("ascii") for x in (vertices,indices,wires)]


def mesh_data(plan,folder):
    counts=Counter(it["part"] for it in plan["items"])
    parts=[]
    for p in plan["parts"]:
        typ={"flange":"法兰","turned":"回转件","plate":"板件","imported":"STEP 模型"}[p["type"]]
        props=[size_text(p)+" mm"]
        if p["bore"]:
            props.append("内孔 Ø"+nice(p["bore"]))
        if p["holes"]:
            h=p["holes"]
            props.append(str(len(h))+" × Ø"+nice(h[0][2]) if len({a[2] for a in h})==1 else str(len(h))+" 孔")
        if "pcd" in p["source"]:
            props.append("分度圆 Ø"+nice(p["source"]["pcd"]))
        parts.append(dict(id=p["id"],name=p["name"],count=counts[p["id"]] if counts else 1,
                          color=p["color"],details="  ·  ".join(props),kind=typ,
                          size=[p["width"],p["height"],p["length"]],volume=round(p["volume"]/1000,2),
                          mesh=compact_mesh(folder/(p["id"]+".stl"))))
    return dict(title=plan["title"],code=plan["project"],revision=plan["revision"],demo=plan["demo"],
                parts=parts,items=plan["items"])


def build_viewer(plan,folder,path):
    payload=mesh_data(plan,folder)
    data=json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    folder=Path(__file__).resolve().parents[1]/"assets"
    template=(folder/"viewer.html").read_text(encoding="utf-8")
    renderer=(folder/"raster.js").read_text(encoding="utf-8")
    need(template.count("__GEOMETRY__")==1 and template.count("__RENDERER__")==1,"预览模板无效")
    path.write_text(template.replace("__RENDERER__",renderer).replace("__GEOMETRY__",data),encoding="utf-8")
    node=shutil.which("node")
    if node:
        # The standalone HTML itself never needs Node.js.
        try:
            r=subprocess.run([node,str(Path(__file__).with_name("poster.cjs")),str(path.with_suffix(".png"))],
                             input=data.encode("utf-8"),capture_output=True,timeout=35)
            return r.returncode==0
        except (OSError,subprocess.TimeoutExpired):
            return False
    return False
