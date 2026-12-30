"""Reopen a single sheet metal flat pattern and flag doubtful geometry."""
from collections import Counter
from pathlib import Path
import argparse,json,math
import ezdxf
from ezdxf.bbox import extents
from model import need


def inspect_flat(cut,reference):
    doc=ezdxf.readfile(cut)
    view=ezdxf.readfile(reference)
    for item in (doc,view):
        audit=item.audit()
        need(item.units==4 and not audit.errors and not audit.fixes,"需明确毫米且无 DXF 审计问题")
    space=doc.modelspace()
    counts=Counter(e.dxftype() for e in space)
    need(counts and not set(counts)-{"LINE","CIRCLE","ARC","LWPOLYLINE"},"切割件存在注释、块或不支持的曲线")
    points=Counter()
    segments=set()
    circles=set()
    def key(p):
        return tuple(round(float(v),5) for v in p[:2])
    def segment(a,b,detail):
        u,v=key(tuple(a)),key(tuple(b))
        edge=(min(u,v),max(u,v),detail)
        need(u!=v and edge not in segments,"零长度或重复切割")
        segments.add(edge)
        points.update((u,v))
    for e in space:
        typ=e.dxftype()
        a=e.dxf
        if typ=="CIRCLE":
            circle=(key(tuple(a.center)),round(a.radius,5))
            need(a.radius>0 and circle not in circles,"重复圆或非法孔径")
            circles.add(circle)
        elif typ=="LINE":
            segment(a.start,a.end,"line")
        elif typ=="ARC":
            segment(e.start_point,e.end_point,("arc",key(tuple(a.center)),round(a.start_angle%360,5)))
        else:
            pts=list(e.get_points("xyb"))
            need(len(pts)<=4 and all(abs(v[2])<1e-10 for v in pts),"多段轮廓须独立验证解析边界，禁止用折线拟合圆")
            if e.closed:pts.append(pts[0])
            for x,y in zip(pts,pts[1:]):
                segment(x,y,"line")
    need(all(v==2 for v in points.values()),"存在开放路径、分支或未合并端点")
    box=extents(space)
    need(box.has_data and box.size.x>0 and box.size.y>0 and abs(box.size.z)<1e-6,"展开非平面或空白")
    ref=extents(view.modelspace())
    need(ref.has_data and math.dist(tuple(box.size),tuple(ref.size))<1e-4,"折弯参考图与切割外形不符")
    return dict(counts=dict(counts),size_mm=list(box.size)[:2],endpoints_paired=True,
                reference_entities=len(view.modelspace()),status="HOLD",
                pending="需核对另存比例、内外环、自交、折弯数量、刀缝与材料方向。")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cut",type=Path)
    parser.add_argument("reference",type=Path)
    args=parser.parse_args()
    print(json.dumps(inspect_flat(args.cut,args.reference),ensure_ascii=False,indent=2))
