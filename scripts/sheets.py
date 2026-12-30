"""Mechanical orthographic drawings for the optional AutoCAD companion."""
from collections import Counter
import math
from model import need,ratio,nice,coord,fields,vector,EPS


class Sheet:
    """Compose in paper millimetres. Store full-size CAD model coordinates."""
    def __init__(self,plan,ident,title,scale,material="",notes=()):
        self.k=ratio(scale)
        self.e=[]
        notes=list(notes)
        if plan["demo"]:
            notes+=["本图用于装配与制图演示，不作加工依据。"]
        self.job=dict(id=ident,title=title,revision=plan["revision"],scale=scale,paper="A3",
                      material=material,notes=notes,note_heading="图样说明",profile="mechanical",
                      entities=self.e,standards=plan["standards"],precision=3,
                      rules=dict(units=4,papers=["A3"],scales=[scale],line_ratio=2,dim_height_min=3.5,
                                 no_literal_dims=True,no_external=True),
                      required_layers={"M-OBJECT":{"weight":50},"M-AXIS":{"style":"AP_CENTER"}})

    def p(self,v):
        return [round(c/self.k,9) for c in v]

    def line(self,a,b,role="object"):
        if math.dist(a,b)>1e-5:
            self.e.append(["line",role,self.p(a),self.p(b)])

    def circle(self,x,y,r,role="object"):
        self.e.append(["circle",role,self.p([x,y]),r/self.k])

    def rect(self,x,y,X,Y,role="object"):
        self.e.append(["rect",role,self.p((x,y)),self.p((X,Y))])

    def text(self,x,y,value,height=3.5,align="center"):
        self.e.append(["text","text",self.p([x,y]),height,value,align])

    def dim(self,direction,a,b,at,fmt="<>"):
        self.e.append(["dim",direction,self.p(a),self.p(b),self.p(at),fmt])

    def axis(self,x,y,r):
        self.line((x-r-4,y),(x+r+4,y),"axis")
        self.line((x,y-r-4),(x,y+r+4),"axis")

    def cut(self,x,y,r,side=1):
        for s in (-1,1):
            z=y+s*(r+10)
            self.line((x,z-3.8),(x,z+3.8),"cut")
            self.line((x-side*14,z),(x,z),"thin")
            self.e.append(["solid","cut",self.p((x,z)),self.p((x-side*4,z+.8)),self.p((x-side*4,z-.8))])
            self.text(x-side*19,z,"A",4.2)

    def hatched(self,x,y,X,Y,tilt):
        # Adjacent components have independent 45 or 135 degree section lines.
        self.rect(x,y,X,Y)
        if not tilt:
            return
        pitch=2.8 if X-x<6 else 4.4 if tilt>0 else 5.3
        start=math.ceil((x+y)/pitch)
        for i in range(start,math.floor((X+Y)/pitch)+1):
            u=i*pitch
            a=max(x,u-Y)
            b=min(X,u-y)
            def vertex(t):
                v=u-t
                return (t,v if tilt<0 else y+Y-v)
            self.line(vertex(a),vertex(b),"hatch")

    def output(self):
        if self.e:
            dim_count=sum(e[0] in ("diameter","dim","radius") for e in self.e)
            if dim_count:
                self.job["rules"]["min_dimensions"]=dim_count
        return self.job


def flange(p,s):
    raw=p["source"]
    need(p["bore"] and len(p["holes"])==raw["count"] and raw.get("start_deg",90)==90 and
         raw["count"]%2==0 and raw["count"]>=4,"正投影法兰模板需中心孔和从正 Y 轴开始的偶数均布孔")
    s.job["flange"]=dict(outer_d=p["width"],bore_d=p["bore"],pitch_d=raw["pcd"],
                          hole_d=raw["hole_d"],count=raw["count"],thickness=p["length"])
    # Hole coordinates are computed from the 3D parameters, including the view translation.
    cx,cy=(25+390*.303)/s.k,165.5/s.k
    s.job["rules"]["holes"]=[dict(layer="M-OBJECT",diameter=raw["hole_d"],
                                  centers=[[cx+x,cy+y] for x,y,d in p["holes"]])]
    s.job["rules"]["min_dimensions"]=5
    s.job["notes"].insert(0,f"{raw['count']} 个通孔在分度圆周上均匀分布。")
    return s.output()


def pin(p,s):
    k=s.k
    length,r=p["length"]*k,p["width"]*k/2
    need(length+2*r<323 and r<84,"轴的视图空间不足，请缩小比例")
    y=164
    x=220-(length+2*r+50)/2
    s.rect(x,y-r,x+length,y+r)
    s.line((x-5,y),(x+length+5,y),"axis")
    s.dim("h",(x,y+r),(x+length,y+r),(x+length/2,y+r+18))
    s.dim("v",(x,y-r),(x,y+r),(x-18,y),"%%c<>")
    center=x+length+50+r
    s.circle(center,y,r)
    s.axis(center,y,r)
    return s.output()


def turned(p,s):
    if len(p["profiles"])==1 and not p["bore"]:
        return pin(p,s)
    need(not p["holes"],"带偏心孔的回转件需独立布置视图")
    k=s.k
    r,b,length=p["width"]*k/2,p["bore"]*k/2,p["length"]*k
    need(r<=97 and length+2*r<=290 and len(p["profiles"])<=2,"标准剖视模板最多两个轴段，或请调整比例")
    x,y=137,164
    x0=315-length/2
    x1=x0+length
    need(x+r+17<x0-14 and x1<366,"回转件视图间距不足")
    visible=0
    for rad in reversed([v["diameter"]*k/2 for v in p["profiles"]]):
        if rad!=visible:
            s.circle(x,y,rad,"object" if rad>visible else "hidden")
        visible=max(visible,rad)
    s.axis(x,y,r)
    if b:
        s.circle(x,y,b)
        s.cut(x,y,r)
    s.line((x0-6,y),(x1+6,y),"axis")
    segs=p["profiles"]
    for sign in (-1,1):
        vertices=[(x0,y+sign*b)]
        for a in segs:
            X=x0+a["offset"]*k
            Y=y+sign*a["diameter"]*k/2
            vertices.extend([(X,Y),(X+a["length"]*k,Y)])
        vertices.append((x1,y+sign*b))
        if b:
            s.e.append(["section","object",[s.p(v) for v in vertices]])
        else:
            for a,c in zip(vertices,vertices[1:]):
                s.line(a,c)
    r0,r1=(g["diameter"]*k/2 for g in (segs[0],segs[-1]))
    if not b and len(segs)==2:
        pos=x0+segs[0]["length"]*k
        s.line((pos,y-min(r0,r1)),(pos,y+min(r0,r1)))
    if b:
        s.text(x0+length/2,min(285,y+r+27),"A-A",4.5)
        s.dim("v",(x1,y-b),(x1,y+b),(x1+15,y),"%%c<>")
    s.dim("v",(x1,y-r1),(x1,y+r1),(x1+33,y),"%%c<>")
    s.dim("h",(x0,y+r0),(x1,y+r1),(x0+length/2,y+r+13))
    if len(segs)>1:
        x2=x0+segs[0]["length"]*k
        s.dim("h",(x2,y-r),(x1,y-r1),(x2,y-r-13))
        s.dim("v",(x0,y-r0),(x0,y+r0),(x0-14,y),"%%c<>")
    return s.output()


def plate(p,s):
    k=s.k
    w,h,t=(p[a]*k for a in ("width","height","length"))
    need(w<282 and h+t<148,"板件过大，请减小出图比例")
    x,y=220,189
    x0,x1=x-w/2,x+w/2
    y0,y1=y-h/2,y+h/2
    s.rect(x0,y0,x1,y1)
    s.dim("h",(x0,y1),(x1,y1),(x,y1+22))
    s.dim("v",(x1,y0),(x1,y1),(x1+18,y))
    bottom=y0-42-t
    s.rect(x0,bottom,x1,bottom+t)
    s.dim("v",(x1,bottom),(x1,bottom+t),(x1+18,bottom+t/2))
    if p["cuts"]:
        cuts=p["cuts"]
        ds=Counter(d for a,b,d in cuts)
        xs,ys=set(),set()
        need(len(cuts)<=4 and len(ds)==1 and len({a for a,b,d in cuts})<=2 and len({b for a,b,d in cuts})<=2,
             "板件模板支持最多两行两列同径孔，其他孔系需布置单独尺寸")
        s.job["rules"]["holes"]=[dict(layer="M-OBJECT",diameter=cuts[0][2],
              centers=[[x/k+a,y/k+b] for a,b,d in cuts])]
        callout=max(cuts,key=lambda v:(v[1],v[0]))
        for a,b,d in cuts:
            X,Y=x+a*k,y+b*k
            radius=d*k/2
            s.circle(X,Y,radius)
            if [a,b,d]==callout:
                n=len(cuts)
                s.e.append(["diameter",s.p((X-37,Y-22)),(f"{n}-" if n>1 else "")+"<> 通孔"])
            s.axis(X,Y,radius)
            if a not in xs:
                edge=x0 if a<=0 else x1
                yref=min(y+c[1]*k for c in cuts if c[0]==a)
                s.dim("h",(edge,y0),(X,yref),(X,y0-14))
                for xedge in [X-radius,X+radius]:
                    s.line((xedge,bottom),(xedge,bottom+t),"hidden")
                s.line((X,bottom-3),(X,bottom+t+3),"axis")
                xs.add(a)
            if b not in ys:
                edge=y0 if b<=0 else y1
                xref=min(x+c[0]*k for c in cuts if c[1]==b)
                s.dim("v",(x0,edge),(xref,Y),(x0-16,Y))
                ys.add(b)
    return s.output()


class Conic(list):
    """Analytic arc/ellipse. Stored points are only for extents and anchors."""
    def __init__(self,c,start,end,circle):
        self.circle=circle
        self.center=c.Location().Coord()[:2]
        major=c.Radius() if circle else c.MajorRadius()
        self.ratio=1.0 if circle else c.MinorRadius()/major
        self.major=tuple(major*x for x in c.XAxis().Direction().Coord()[:2])
        if c.Axis().Direction().Z()<0:
            start,end=-end,-start
        self.span=min(math.tau,end-start)
        self.start=start%math.tau
        self.end=self.start+self.span
        need(self.span>1e-9,"退化投影曲线")
        u,v=self.major
        candidates=[self.start,self.end]
        for angle in (math.atan2(-v*self.ratio,u),math.atan2(u*self.ratio,v)):
            for a in [angle,angle+math.pi]:
                if (a-self.start)%math.tau<=self.span+EPS:
                    candidates.append(a)
        x,y=self.center
        super().__init__([(x+u*math.cos(t)-v*self.ratio*math.sin(t),
                           y+v*math.cos(t)+u*self.ratio*math.sin(t)) for t in candidates])

    def emit(self,s,origin,offset,mag,layer):
        center=s.p([origin[i]+(self.center[i]-offset[i])*mag for i in (0,1)])
        axis=s.p([m*mag for m in self.major])
        if self.circle or abs(1-self.ratio)<1e-10:
            r=math.hypot(*axis)
            if abs(self.span-math.tau)<1e-8:
                s.e.append(["circle",layer,center,r])
            else:
                a=math.atan2(axis[1],axis[0])+self.start
                s.e.append(["arc",layer,center,r,math.degrees(a),math.degrees(a+self.span)])
        else:
            t0,t1=self.start,self.end
            if abs(self.span-math.tau)<1e-8:
                t0,t1=0,math.tau
            s.e.append(["ellipse",layer,center,axis,self.ratio,t0,t1])


def projected(shape,direction,right,hidden=False,rounds=None):
    from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Circle,GeomAbs_Line,GeomAbs_Ellipse,GeomAbs_BSplineCurve
    ctx=HLRBRep_Algo()
    ctx.Add(shape)
    ctx.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(),gp_Dir(*direction),gp_Dir(*right))))
    ctx.Update()
    ctx.Hide()
    output=HLRBRep_HLRToShape(ctx)
    sets=[output.VCompound(),output.OutLineVCompound(),output.Rg1LineVCompound()]
    if hidden:
        sets=[output.HCompound(),output.OutLineHCompound()]
    lines=[]
    for comp in sets:
        if comp.IsNull():
            continue
        iterator=TopExp_Explorer(comp,TopAbs_EDGE)
        while iterator.More():
            curve=BRepAdaptor_Curve(TopoDS.Edge_s(iterator.Current()))
            if rounds is not None and curve.GetType()==GeomAbs_Circle and abs(
                    curve.LastParameter()-curve.FirstParameter()-math.tau)<1e-6:
                c=curve.Circle()
                rounds.append((c.Location().X(),c.Location().Y(),c.Radius()))
                iterator.Next()
                continue
            u,v=curve.FirstParameter(),curve.LastParameter()
            kind=curve.GetType()
            if kind in (GeomAbs_Circle,GeomAbs_Ellipse):
                geometry=curve.Circle() if kind==GeomAbs_Circle else curve.Ellipse()
                lines.append(Conic(geometry,u,v,kind==GeomAbs_Circle))
            else:
                start=curve.Value(u).Coord()[:2]
                end=curve.Value(v).Coord()[:2]
                if kind==GeomAbs_BSplineCurve:
                    # Some circles viewed edge-on have a collinear B-spline representation.
                    spline=curve.BSpline()
                    dx,dy=end[0]-start[0],end[1]-start[1]
                    size=math.hypot(dx,dy)
                    need(size>EPS,"闭合样条需精确曲线转换，停止出图")
                    for j in range(1,spline.NbPoles()+1):
                        p=spline.Pole(j)
                        a,b=p.X()-start[0],p.Y()-start[1]
                        need(abs(a*dy-b*dx)<=EPS*size and -EPS<=a*dx+b*dy<=size*size+EPS,
                             "非直线样条，改用精确 SPLINE 或原生工程图，禁止折线拟合")
                else:
                    need(kind==GeomAbs_Line,f"未适配解析投影曲线 {kind}")
                if math.dist(start,end)>EPS:
                    lines.append([start,end])
            iterator.Next()
    return lines


def place_lines(s,lines,cx,cy,magnification,layer="thin",space=None,offset=None):
    pts=[p for group in lines for p in group]
    need(pts,"无可见投影")
    x,y=zip(*pts)
    if space:
        need((max(x)-min(x))*magnification<=space[0]+EPS and
             (max(y)-min(y))*magnification<=space[1]+EPS,"视图太大，请调整比例")
    if offset is None:
        offset=((max(x)+min(x))/2,(max(y)+min(y))/2)
    for group in lines:
        if isinstance(group,Conic):
            group.emit(s,(cx,cy),offset,magnification,layer)
            continue
        pp=[]
        for a,b in group:
            v=s.p([cx+(a-offset[0])*magnification,cy+(b-offset[1])*magnification])
            if not pp or math.dist(pp[-1],v)>EPS:
                pp.append(v)
        need(len(pp)==2,"投影仅接受解析直线或二次曲线")
        s.e.append(["line",layer,*pp])


def ortho(s,shape,direction,right,at,offset,show_hidden):
    """Keep true circles as circles, and remove coincident hidden duplicates."""
    seen=set()
    groups=[]
    for hidden in ([False,True] if show_hidden else [False]):
        circles=[]
        paths=projected(shape,direction,right,hidden,circles)
        keep=[]
        arcs=[]
        for path in paths:
            seq=tuple((round(x,6),round(y,6)) for x,y in path)
            token=("L",min(seq,seq[::-1]))
            if token not in seen:
                keep.append(path)
                seen.add(token)
        for a,b,r in circles:
            token=("C",round(a,6),round(b,6),round(r,6))
            if token not in seen:
                arcs.append((a,b,r))
                seen.add(token)
        groups.append(("hidden" if hidden else "object",keep,arcs))
    need(seen,"没有得到可见投影")
    for layer,paths,circles in reversed(groups):
        if paths:
            place_lines(s,paths,*at,s.k,layer,offset=offset)
        for a,b,r in circles:
            s.circle(at[0]+s.k*(a-offset[0]),at[1]+s.k*(b-offset[1]),s.k*r,layer)
    _,paths,rounds=groups[0]
    def mapped(a,b):
        return (at[0]+s.k*(a-offset[0]),at[1]+s.k*(b-offset[1]))
    dots=[mapped(a,b) for line in paths for a,b in line]
    circles=[]
    for a,b,r in rounds:
        cx,cy=mapped(a,b)
        radius=r*s.k
        dots.extend([(cx-radius,cy),(cx+radius,cy),(cx,cy-radius),(cx,cy+radius)])
        circles.append((cx,cy,radius))
    need(dots,"可见投影为空，请检查模型或视向")
    return dots,circles


def parts_table(s,plan):
    parts=plan["parts"]
    q=Counter(i["part"] for i in plan["items"])
    need(len(parts)<=6,"明细表模板支持最多六种零件")
    x=[315,329,360,398,415]
    n=len(parts)
    low=49
    high=low+12*(n+1)
    s.line((x[0],low),(x[0],high))
    s.line((x[0],high),(x[-1],high))
    for p in x[1:-1]:
        s.line((p,low),(p,high),"table")
    for j in range(1,n+1):
        s.line((x[0],low+j*12),(x[-1],low+j*12),"table" if j>1 else "object")
    rows=[["序号","图号","名称","数量"]]
    for j,p in enumerate(parts,1):
        need(len(p["id"])<=12 and len(p["name"])<=9,"明细表过长，请调整布局")
        rows.append([str(j),p["id"],p["name"],str(q[p["id"]])])
    for j,row in enumerate(rows):
        for i,text in enumerate(row):
            s.text((x[i]+x[i+1])/2,low+6+j*12,text,2.7 if i==1 else 2.8)


def meridian(s,p,item,origin,y0,index):
    # X=0 cuts circular material in intervals. Axial pins are shown unhatched.
    x,y,z=item["xyz"]
    k=s.k
    need(p["type"]!="plate","含矩形零件的装配请使用通用正投影视图")
    centers=[(*coord(item,cut),cut[2]) for cut in p["cuts"]]
    def chord(cx,cy,r):
        if abs(cx)>=r-EPS:
            return None
        span=math.sqrt(r*r-cx*cx)
        return (cy-span,cy+span)
    for section in p["profiles"]:
        hit=chord(x,y,section["diameter"]/2)
        if not hit:
            continue
        lo,hi=hit
        intervals=[(lo,hi)]
        for X,Y,D in centers:
            inner=chord(X,Y,D/2)
            if inner:
                m,n=inner
                split=[]
                for a,b in intervals:
                    if m>=b or n<=a:
                        split.append((a,b))
                    else:
                        if a+EPS<m:
                            split.append((a,m))
                        if n+EPS<b:
                            split.append((n,b))
                intervals=split
        for a,b in intervals:
            u=origin+(z+section["offset"])*k
            U=u+section["length"]*k
            v=y0+a*k
            V=y0+b*k
            hatch=(1 if index%2 else -1) if p["cuts"] else 0
            if len(p["profiles"])==1:
                s.hatched(u,v,U,V,hatch)
            else:
                # Each stepped ring is drawn afterwards as one continuous cut polygon.
                need(abs(x)<EPS and p["bore"] and not p["holes"],"此剖切仅支持居中阶梯套")
    if len(p["profiles"])>1:
        for sign in (-1,1):
            path=[(origin+z*k,y0+(y+sign*p["bore"]/2)*k)]
            for seg in p["profiles"]:
                start=origin+(z+seg["offset"])*k
                level=y0+(y+sign*seg["diameter"]/2)*k
                path.extend([(start,level),(start+seg["length"]*k,level)])
            path.append((origin+(z+p["length"])*k,path[0][1]))
            s.e.append(["section","object",[s.p(v) for v in path]])


def axial(s,plan,shape,box):
    k=s.k
    parts={p["id"]:p for p in plan["parts"]}
    items=plan["items"]
    data=plan["assembly"]["axial_sheet"]
    fields(data,{"leaders"},["leaders"])
    need(abs(box[0]+box[3])+abs(box[1]+box[4])<EPS,"轴向装配模板要求以原点为中心")
    front_x,cy=123,164
    r=box[4]*k
    length=(box[5]-box[2])*k
    need(r<=84 and length<=53,"轴向总装图需调小比例")
    left=252-length/2
    origin=left-box[2]*k
    right=left+length
    ortho(s,shape,(0,0,1),(1,0,0),(front_x,cy),(0,0),False)
    s.axis(front_x,cy,r)
    s.cut(front_x,cy,r)
    s.text(252,278,"A-A",4.5)
    s.line((left-5,cy),(right+5,cy),"axis")
    first_holes=True
    for item in items:
        p=parts[item["part"]]
        meridian(s,p,item,origin,cy,list(parts).index(p["id"])+1)
        if p["type"]=="flange" and first_holes:
            first_holes=False
            pitch=p["source"]["pcd"]*k/2
            s.circle(front_x,cy,pitch,"axis")
            for h in p["holes"]:
                x,y=coord(item,h)
                if abs(x)<EPS:
                    s.line((left-4,cy+y*k),(right+4,cy+y*k),"axis")
                elif abs(y)>EPS:
                    u,v=x*k,y*k
                    ratio_=(h[2]*k/2+2.5)/pitch
                    s.line((front_x+u*(1-ratio_),cy+v*(1-ratio_)),
                           (front_x+u*(1+ratio_),cy+v*(1+ratio_)),"axis")
    for ident,view,target,c in data["leaders"]:
        need(view in ("section","front") and ident in parts,"请确认引出线的零件及视图")
        n=list(parts).index(ident)+1
        u,v=vector(target,2)
        x,y=(front_x if view=="front" else origin)+u*k,cy+v*k
        X,Y=vector(c,2)
        length_=math.hypot(X-x,Y-y)
        need(length_>7,"序号与引出点过近")
        s.line((x,y),(X+6*(x-X)/length_,Y+6*(y-Y)/length_),"thin")
        s.circle(x,y,.58,"object")
        s.circle(X,Y,6,"thin")
        s.text(X,Y,str(n),3.7)
    top=[max(i["xyz"][1]+p["height"]/2 for i in items if i["part"]==p["id"])
         for p in parts.values() if any(i["part"]==p["id"] for i in items)]
    h=max(top)*k
    s.dim("v",(origin,cy-h),(origin,cy+h),(303,cy),"%%c<>")
    def cut_limit(z):
        return cy+k*max(i["xyz"][1]+seg["diameter"]/2 for i in items
                 for seg in parts[i["part"]]["profiles"] if abs(i["xyz"][0])<EPS
                 and abs(i["xyz"][2]+seg["offset"]+(seg["length"] if z==box[5] else 0)-z)<EPS)
    s.dim("h",(left,cut_limit(box[2])),(right,cut_limit(box[5])),(252,cy+h+17))
    bore=min(parts[i["part"]]["bore"] for i in items if abs(i["xyz"][0])+abs(i["xyz"][1])<EPS)
    if bore:
        s.dim("v",(right,cy-bore*k/2),(right,cy+bore*k/2),(289,cy),"%%c<>")
    iso=projected(shape,(1,-1,1),(1,1,0))
    place_lines(s,iso,364,208,.5,"thin",(94,100))
    s.text(364,153,"轴测图  1:2",3.2)
    parts_table(s,plan)


def general_views(s,shape,box,axon=False):
    k=s.k
    x,y,z,X,Y,Z=box
    w,h,t=X-x,Y-y,Z-z
    need((w+t)*k<205 and (h+t)*k<157,"通用视图版面不足，请缩小比例")
    mid=171
    xx=174-(t*k+36)/2
    yy=mid+(t*k+36)/2
    x1=xx+(w+t)*k/2+36
    y1=yy-(h+t)*k/2-36
    xc,yc,zc=(x+X)/2,(y+Y)/2,(z+Z)/2
    views=[]
    for direction,right,a,b,offset in [((0,0,1),(1,0,0),xx,yy,(xc,yc)),
            ((-1,0,0),(0,0,1),x1,yy,(zc,yc)),((0,1,0),(1,0,0),xx,y1,(xc,-zc))]:
        dots,circles=ortho(s,shape,direction,right,(a,b),offset,True)
        views.append((dots,circles))
        marks={}
        for gx,gy,r in circles:
            key=(round(gx,6),round(gy,6))
            marks[key]=max(marks.get(key,0),r)
        for (gx,gy),r in marks.items():
            if r<.7:
                continue
            pad=r+min(4,max(1.25,r*.45))
            s.line((gx-pad,gy),(gx+pad,gy),"axis")
            s.line((gx,gy-pad),(gx,gy+pad),"axis")
    def anchor(index,axis,value,prefer_high):
        pts=views[index][0]
        tol=min(abs(p[axis]-value) for p in pts)+1e-5
        options=[p for p in pts if abs(p[axis]-value)<=tol]
        pos=list((max if prefer_high else min)(options,key=lambda xy:xy[1-axis]))
        pos[axis]=value
        return pos
    circular=any(max(abs(a-xx),abs(b-yy),abs(2*r-w*k),abs(2*r-h*k))<.001 for a,b,r in views[0][1])
    if circular:
        s.line((x1-t*k/2-4,yy),(x1+t*k/2+4,yy),"axis")
        s.line((xx,y1-t*k/2-4),(xx,y1+t*k/2+4),"axis")
        s.dim("v",anchor(1,1,yy-h*k/2,True),anchor(1,1,yy+h*k/2,True),(x1+t*k/2+13,yy),"%%c<>")
    else:
        s.dim("h",anchor(0,0,xx-w*k/2,True),anchor(0,0,xx+w*k/2,True),(xx,yy+h*k/2+12))
        s.dim("v",anchor(0,1,yy-h*k/2,False),anchor(0,1,yy+h*k/2,False),(xx-w*k/2-13,yy))
    s.dim("h",anchor(1,0,x1-t*k/2,True),anchor(1,0,x1+t*k/2,True),(x1,yy+h*k/2+12))
    if axon:
        iso=projected(shape,(1,-1,1),(1,1,0))
        pts=[pt for group in iso for pt in group]
        xx1,yy1=zip(*pts)
        sc=fit_scale(max(xx1)-min(xx1),max(yy1)-min(yy1),0,width=98,height=132)
        place_lines(s,iso,356,182,ratio(sc))
        s.text(356,103,"轴测图  "+sc,3.5)


def fit_scale(w,h,t,width=200,height=150):
    for sc in ("100:1","50:1","20:1","10:1","5:1","2:1","1:1","1:2","1:5","1:10",
               "1:20","1:50","1:100","1:200","1:500","1:1000","1:2000","1:5000","1:10000"):
        k=ratio(sc)
        if (w+t)*k<=width and (h+t)*k<=height:
            return sc
    raise ValueError("零件不适合该图框，请指定比例并检查单位")


def drawing_jobs(plan,models):
    """Build individual jobs, never silently drop a failed sheet."""
    jobs=[]
    failures={}
    def fallback(s,ident):
        from solids import read_step,bounds
        obj,_=read_step(models/(ident+".step"))
        general_views(s,obj,bounds(obj),axon=True)
        s.job["notes"].insert(0,"仅示投影轮廓和外形尺寸，内部结构及细部尺寸待补。")
        return s.output()
    for p in plan["parts"]:
        try:
            need(plan["projection"]=="first","AutoCAD 同步图仅支持第一角法，第三角法请使用 SOLIDWORKS 原生图")
            processing=list(p["notes"])
            fields=p["source"].get("bom",{})
            treatment="，".join(label+" "+fields[f] for f,label in (("heat","热处理"),("finish","表面处理")) if fields.get(f))
            if treatment:
                processing.append(treatment)
            s=Sheet(plan,p["id"],p["name"],p["scale"],p["material"],processing)
            s.job["revision"]=fields.get("revision",plan["revision"])
            try:
                job={"flange":flange,"turned":turned,"plate":plate}[p["type"]](p,s)
            except ValueError:
                s=Sheet(plan,p["id"],p["name"],p["scale"],p["material"],processing)
                s.job["revision"]=fields.get("revision",plan["revision"])
                job=fallback(s,p["id"])
            jobs.append(job)
        except (ValueError,KeyError,TypeError,IndexError,RuntimeError) as exc:
            failures[p["id"]]=str(exc)
    if plan["items"]:
        try:
            from solids import read_step,bounds
            need(plan["projection"]=="first","第三角法请使用 SOLIDWORKS 原生图")
            assy=plan["assembly"]
            ident=plan["project"]
            shape,_=read_step(models/(ident+".step"))
            s=Sheet(plan,ident,plan["title"],assy.get("scale","1:1"),"装配图",assy.get("notes",[]))
            if assy.get("axial_sheet"):
                axial(s,plan,shape,bounds(shape))
                s.job["notes"].insert(0,"按明细栏核对零件数量，装配时对齐上下法兰孔位。")
            else:
                general_views(s,shape,bounds(shape),axon=True)
                parts_table(s,plan)
                s.job["notes"].insert(0,"仅示装配外形，配合与内部细节见零件图。")
            jobs.insert(0,s.output())
        except (ValueError,KeyError,TypeError,IndexError,RuntimeError) as exc:
            failures[plan["project"]]=str(exc)
    return {"jobs":jobs},failures
