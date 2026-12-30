"""A2 independent manufacturing reference sheets from verified STEP geometry."""
import json,math,sys,subprocess,os
from pathlib import Path
from collections import Counter
from model import need,write,load,nice,ratio
from solids import read_step,bounds
from sheets import Sheet,projected,Conic,ortho,place_lines,fit_scale
from verify_dxf import verify,read,check,shape_signature
from gb_plate import new_doc
from draft import border,layer_specs
import ezdxf
from ezdxf.enums import TextEntityAlignment
from ezdxf.math import Vec3


def sheet(plan,key,title,scale,material,notes):
    x=Sheet(plan,key,title,scale,material,notes)
    x.job.update(paper="A2",orientation="landscape",frame=True)
    return x


def save_sheet(s,path):
    doc=new_doc()
    doc.header["$LTSCALE"]=1/s.k
    cfg=doc.dimstyles.get("MM")
    cfg.dxf.dimscale=1/s.k
    layers=layer_specs(s.job)
    for role,(name,c,lw,lt) in layers.items():
        doc.layers.add(name,color=c,lineweight=lw,linetype={"AP_CENTER":"GB_AX","AP_HIDDEN":"GB_HID"}.get(lt,lt))
    m=doc.modelspace()
    expected=[]
    def point(p):
        return Vec3(p)
    for entry in s.e+border(s.job):
        k,role,*args=entry
        if k=="dim":
            p,q,at,fmt=args
            style="MM"
            dim=m.add_linear_dim(at,p,q,angle=90 if role=="v" else 0,dimstyle=style,dxfattribs={"layer":layers["dim"][0]})
            if fmt!="<>":
                dim["dimpost"]=fmt
            dim.render()
            expected.append(abs(q[0]-p[0]) if role=="h" else abs(q[1]-p[1]))
            continue
        if k=="callout":
            point0,diam,where,count=args
            cx,cy=point0
            left,right=(cx-diam/2,cy),(cx+diam/2,cy)
            dim=m.add_linear_dim((cx,where[1]),left,right,dimstyle="MM",dxfattribs={"layer":layers["dim"][0]})
            dim["dimpost"]=(str(count)+"-" if count>1 else "")+"%%c<>"
            dim.set_location(where,leader=True)
            dim.render()
            expected.append(diam)
            continue
        attrs={"layer":layers[role][0]}
        if k=="line":
            m.add_line(*args,dxfattribs=attrs)
        elif k=="circle":
            m.add_circle(*args,dxfattribs=attrs)
        elif k=="arc":
            m.add_arc(*args,dxfattribs=attrs)
        elif k=="ellipse":
            pt,ax,r,t0,t1=args
            m.add_ellipse(pt,ax,r,t0,t1,dxfattribs=attrs)
        elif k=="rect":
            (x,y),(X,Y)=args
            m.add_lwpolyline([(x,y),(X,y),(X,Y),(x,Y)],close=True,dxfattribs=attrs)
        elif k=="solid":
            m.add_solid(args,dxfattribs=attrs)
        elif k=="text":
            pos,h,txt,*align=args
            txt=str(txt)
            need(0<len(txt)<=120 and "%<" not in txt and "\n" not in txt,"非法文字")
            align=align[0] if align else "center"
            mode={"left":TextEntityAlignment.MIDDLE_LEFT,"right":TextEntityAlignment.MIDDLE_RIGHT,
                  "center":TextEntityAlignment.MIDDLE_CENTER}[align]
            m.add_text(txt,height=h/s.k,dxfattribs=dict(attrs,style="CN")).set_placement(pos,align=mode)
        else:
            raise ValueError("没有对应原生 DXF 表达 "+k)
    doc.set_modelspace_vport(450/s.k,center=(297/s.k,210/s.k))
    from ezdxf.bbox import extents
    box=extents(m)
    need(box.extmin.x>=-1e-4 and box.extmin.y>=-1e-4 and box.extmax.x<=594/s.k+.01 and box.extmax.y<=420/s.k+.01,
         "投影或文字越过纸面")
    counts=dict(Counter(e.dxftype() for e in m))
    with path.open("x",encoding="utf8") as f:
        doc.write(f)
    report=verify(path,dict(counts=counts,dimensions=expected))
    report["extents_checked"]=True
    return report


def selected_scale(sizes):
    w,b,h=sizes
    for name in ("5:1","2:1","1:1","1:2","1:5","1:10","1:20","1:50","1:100"):
        k=ratio(name)
        if w*k<=202 and b*k<=133 and h*k<=123 and (b+h)*k<=225:
            return name
    raise ValueError("该件需增加独立视图或改变图幅")


def positions(s,shape,outline,mechanism=False):
    x,y,z,X,Y,Z=outline
    w,b,h=X-x,Y-y,Z-z
    cx,cy,cz=(x+X)/2,(y+Y)/2,(z+Z)/2
    ox,oy=159,307
    side=345
    top=143
    k=s.k
    views=[]
    for normal,right,at,center in [((0,-1,0),(1,0,0),(ox,oy),(cx,cz)),
        ((-1,0,0),(0,-1,0),(side,oy),(-cy,cz)),
        ((0,0,1),(1,0,0),(ox,top),(cx,cy))]:
        views.append(ortho(s,shape,normal,right,at,center,not mechanism))
    for pts,arcs in views:
        centers={}
        for gx,gy,r in arcs:
            key=(round(gx,7),round(gy,7))
            centers[key]=max(r,centers.get(key,0))
        if len(centers)<10:
            for (gx,gy),r in centers.items():
                if r>1:
                    s.axis(gx,gy,r)
    for a,Y0,tag in [(ox,oy-h*k/2-11,"主视图"),(side,oy-h*k/2-11,"左视图"),(ox,top-b*k/2-30,"俯视图")]:
        s.text(a,Y0,tag,3.5)
    def extremum(view,axis,coordinate,high):
        pts=views[view][0]
        dist=min(abs(p[axis]-coordinate) for p in pts)
        need(dist<.003,"视图极点与模型包围盒不符")
        choices=[p for p in pts if abs(p[axis]-coordinate)<dist+.0001]
        p=list((max if high else min)(choices,key=lambda pt:pt[1-axis]))
        p[axis]=coordinate
        return p
    dia_x=any(abs(2*r-b*k)<1e-6 and abs(h-b)<1e-6 for u,v,r in views[1][1])
    dia_z=any(abs(2*r-w*k)<1e-6 and abs(w-b)<1e-6 for u,v,r in views[2][1])
    dia_y=any(abs(2*r-w*k)<1e-6 and abs(w-h)<1e-6 for u,v,r in views[0][1])
    s.dim("h",extremum(0,0,ox-w*k/2,True),extremum(0,0,ox+w*k/2,True),(ox,oy+h*k/2+18),"%%c<>" if dia_z else "<>")
    if not dia_y:
        s.dim("v",extremum(0,1,oy-h*k/2,False),extremum(0,1,oy+h*k/2,False),(ox-w*k/2-17,oy),"%%c<>" if dia_x else "<>")
    if not dia_x and not dia_z:
        s.dim("h",extremum(1,0,side-b*k/2,True),extremum(1,0,side+b*k/2,True),(side,oy+h*k/2+18))
    iso=projected(shape,(1,-1,1),(1,1,0))
    allpts=[pt for group in iso for pt in group]
    xs,ys=zip(*allpts)
    mag=fit_scale(max(xs)-min(xs),max(ys)-min(ys),0,width=146,height=126)
    place_lines(s,iso,500,311,ratio(mag),layer="thin")
    s.text(500,234,"轴测图  "+mag,3.4)
    return (ox-w*k/2,top-b*k/2)


def table(s,plan):
    xs=[329,350,392,455,528,566,589]
    start=49
    height=11
    rows=[["序号","图号","名称","材料","来源","数量"]]
    counts=Counter(e["part"] for e in plan["items"])
    for n,p in enumerate(plan["parts"],1):
        rows.append([str(n),p["id"],p["name"],p["material"],p["source"]["bom"]["source"],str(counts[p["id"]])])
    need(len(rows)<=15,"项目表格需另起页")
    ceiling=start+height*len(rows)
    s.line((xs[0],start),(xs[-1],start))
    for x in xs[:-1]:
        s.line((x,start),(x,ceiling),"table" if x!=xs[0] else "object")
    for n,row in enumerate(rows):
        y=start+(n+1)*height
        s.line((xs[0],y),(xs[-1],y),"object" if n in (0,len(rows)-1) else "table")
        for idx,val in enumerate(row):
            s.text((xs[idx]+xs[idx+1])/2,y-height/2,val,2.9)
    return rows


def verify_table(path,rows,scale):
    m=read(path).modelspace()
    contents={}
    for e in m.query("TEXT"):
        p=e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
        contents[(round(p.x*scale,4),round(p.y*scale,4))]=e.dxf.text
    xs=[329,350,392,455,528,566,589]
    for i,row in enumerate(rows):
        for j,text in enumerate(row):
            need(contents.get(((xs[j]+xs[j+1])/2,54.5+11*i))==text,f"明细表 {i}/{j} 不一致")
    return len(rows)-1


def technical(s,x,y,title,strings):
    s.text(x,y,title,4.8,"left")
    s.line((x,y-7),(x+133,y-7),"thin")
    for i,txt in enumerate(strings):
        need(len(txt)<=39,"技术要求过长，请核对图纸版面")
        s.text(x,y-16-i*10,txt,3.1,"left")


def blueprint(machine,plan,p,shape):
    bounds3=bounds(shape)
    w,b,h=p["bbox"]
    scale=selected_scale([w,b,h])
    note=p["source"]["bom"]
    is_buy=note["source"]!="自制"
    notes=["设计参考，未经签审，禁止直接加工。","按尺寸检测，禁止按视图比例反推未注尺寸。"]
    s=sheet(plan,p["id"],p["name"],scale,p["material"],notes)
    X,Y=positions(s,shape,bounds3)
    k=s.k
    holes=p["holes"]
    if holes:
        # Show a real diameter and explicit symmetric hole locations on the plan.
        a,c,d=max(holes,key=lambda q:(q[0],q[1]))
        center=(X+a*k,Y+c*k)
        s.e.append(["callout","dim",s.p(center),d,s.p((center[0]+30,Y+b*k+22)),len(holes)])
        xs=sorted(set(q[0] for q in holes))
        ys=sorted(set(q[1] for q in holes))
        if len(xs)<=2 and len(ys)<=2:
            for ix,x in enumerate(xs):
                m=X+x*k
                ref=(X,Y) if not ix else (X+xs[ix-1]*k,Y+min(ys)*k)
                s.dim("h",ref,(m,Y+min(ys)*k),(m,Y-14))
            for y in ys:
                n=Y+y*k
                s.dim("v",(X,Y if y<=b/2 else Y+b*k),(X+min(xs)*k,n),(X-15,n))
    extra=[p["note"]] if p["note"] else []
    if p["construction"] in ("tube","slot"):
        extra.append("型材以切割清单净长计，锯缝及端面加工另计。")
    if p["construction"]=="saddle":
        extra.append("槽中心在上边中点，槽轴平行于长度方向。")
    if p["construction"]=="cover":
        e=machine.job["cover"]
        extra.extend([f"板厚 {nice(e['thickness'])}，内半径 {nice(e['inside_radius'])}，两道内折 90°。",
                      "折弯文件与切割文件分开，首件试折。"])
    if is_buy:
        extra.append("仅按外形包络占位，接口以获准型号图纸为准。")
    technical(s,326,181,"采购接口" if is_buy else "加工说明",[
        "材料   "+p["material"],"热处理   "+note["heat"],"表面处理   "+note["finish"],
        "来源   "+note["source"],*extra])
    return s


def cover_cut_sheet(machine,plan,folder):
    f=load(folder/"罩壳展开/check.json")
    w,h=f["flat_mm"]
    s=sheet(plan,machine.prefix+"-F","外罩展开","1:2",machine.job["cover"]["material"],
             ["理论尺寸。折弯方向和刀具按现场工艺复核。","此图不能作为切割几何使用。"])
    x,y=103,101
    X,Y=x+w*s.k,y+h*s.k
    s.rect(x,y,X,Y)
    for b in f["bend_y_mm"]:
        s.line((x,y+b*s.k),(X,y+b*s.k),"axis")
        s.text(X+8,y+b*s.k,"向上 90°",3.3,"left")
    s.dim("h",(x,Y),(X,Y),((x+X)/2,Y+22))
    s.dim("v",(x,y),(x,Y),(x-32,(y+Y)/2))
    for mark,edge in zip(f["bend_y_mm"],(y,Y)):
        pos=y+mark*s.k
        s.dim("v",(x,edge),(x,pos),(x-14,pos))
    technical(s,326,318,"展开与折弯核算",[
        "两道折弯均为 90°，折弯线另层。","厚度 t = "+nice(machine.job["cover"]["thickness"])+" mm",
        "内半径 R = "+nice(machine.job["cover"]["inside_radius"])+" mm",
        "K = "+nice(machine.job["cover"]["k"]),
        f"单折展开补偿 BA = {f['ba_each_mm']:.4f} mm",f"单折扣除 BD = {f['bd_each_mm']:.4f} mm",
        "以外尺寸定义宽度与腿高。","先试折校准，修正展开与成形公差后再放行。"])
    technical(s,326,184,"文件用途",["CUT.dxf 为名义几何，不含刀缝。","BEND 图仅供折弯工读图，不得下机。",
                  "热处理   "+f["heat"],"表面处理   "+f["finish"]])
    return s


def assembly_sheet(machine,plan,obj,welding=False):
    x,y,z,X,Y,Z=bounds(obj)
    w,b,h=X-x,Y-y,Z-z
    scale=selected_scale([w,b,h])
    key=machine.prefix+"-W" if welding else plan["project"]
    title="焊接示意" if welding else plan["title"]
    s=sheet(plan,key,title,scale,"焊接件" if welding else "装配图",
        ["示教用图，未经工艺和安全审查，不得投产。","尺寸为名义值，接口与紧固件按实际选型复核。"])
    positions(s,obj,(x,y,z,X,Y,Z),True)
    if not welding:
        notes=[f"{len(machine.parts)} 种，{len(machine.items)} 件，含占位件。"]
        if machine.stroke:
            notes.append(f"直线运动采样行程 {nice(machine.stroke)} mm。")
        notes+=["核查明细、定位基准及安装接口。","防护、急停和运动安全需专项评审。"]
        if machine.job["kind"]=="pusher":
            notes.insert(1,"水平气缸初选 Ø40，外径包络 Ø52。")
        if machine.job["kind"]=="fixture":
            notes.insert(1,"按三支承、两侧挡、一端挡定位。")
        technical(s,286,218,"装配要求",notes[:3])
        return s,table(s,plan)
    technical(s,320,204,"焊接接头表",[
          f"{row[0]}   {row[1]}，共 {row[2]} 处，z{nice(row[3])}" for row in machine.welds])
    technical(s,320,145,"制造与检验",["示意符号指向典型接头，焊接工艺另审。","先定位点固，对称施焊，控制热变形。",
            "接头坡口、焊材、检验方法和验收等级待核。","焊后复核基准面和对角线，按批准图检验。"])
    for index,row in enumerate(machine.welds):
        if machine.job["kind"]=="fixture":
            a=159+(100-180)*s.k
            b=307+(16-(z+Z)/2)*s.k
        else:
            a=159+(w/2-machine.t/2)*s.k if index!=1 else 345+(Y-y-machine.t*2)/2*s.k
            b=307+((machine.H-machine.t if index!=2 else machine.H)-(z+Z)/2)*s.k
        target=(a+26,b+23) if index!=2 else (a+23,b-29)
        if index==1:
            target=(a+18,b-29)
        if machine.job["kind"]=="fixture":
            target=(a-64,b-24)
        u,v=target
        s.line((a,b),target,"thin")
        r=math.hypot(u-a,v-b)
        dx,dy=(u-a)/r,(v-b)/r
        s.e.append(["solid","cut",s.p((a,b)),s.p((a+dx*4-dy*.65,b+dy*4+dx*.65)),s.p((a+dx*4+dy*.65,b+dy*4-dx*.65))])
        s.line((u,v),(u+32,v),"thin")
        s.line((u+11,v),(u+11,v+5),"thin")
        s.line((u+11,v+5),(u+16,v),"thin")
        s.text(u+5,v+3.3,"z"+nice(row[3]),3)
        s.text(u+24,v+3.3,row[0],3)
    return s,None


def build_drawings(machine,plan,folder,mode):
    from sw import cad_script
    drawings=folder/"二维工程图"
    drawings.mkdir()
    modeldir=folder/"三维模型"
    title=plan["project"]
    assembly,_=read_step(modeldir/(title+".step"))
    items=[]
    expected={}
    all_pairs=[assembly_sheet(machine,plan,assembly)]
    if machine.welds:
        all_pairs.append(assembly_sheet(machine,plan,assembly,True))
    if machine.job.get("cover"):
        all_pairs.append((cover_cut_sheet(machine,plan,folder),None))
    for p in plan["parts"]:
        obj,_=read_step(modeldir/(p["id"]+".step"))
        all_pairs.append((blueprint(machine,plan,p,obj),None))
    evidence={}
    table_count=0
    for paper,tabledata in all_pairs:
        key=paper.job["id"]
        home=drawings/key
        home.mkdir()
        original=home/(key+".dxf")
        rec=save_sheet(paper,original)
        if tabledata:
            table_count=verify_table(original,tabledata,paper.k)
        expected[key]=(paper,tabledata,rec)
        evidence[key]=dict(scale=paper.job["scale"],dimensions=rec["dimensions"],entities=rec["counts"],
                          paper="A2",title=paper.job["title"])
        items.append(dict(id=key,source=original.relative_to(folder).as_posix(),paper="A2",
              scale=paper.job["scale"],window=[0,0,594/paper.k,420/paper.k],
              rules=dict(no_literal_dims=True,units=4,min_dimensions=len(rec["dimensions"]))))
    write(folder/"cad-input.json",dict(jobs=items))
    if mode=="cad":
        helper=cad_script()
        need(helper is not None,"需配套 autocad-skill")
        p=subprocess.run([sys.executable,"-B",str(helper),"run",str(folder/"cad-input.json"),"-o",str(folder/"CAD回读")],
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env={**os.environ,"PYTHONUTF8":"1"})
        (folder/"cad-run.log").write_bytes(p.stdout)
        proof=load(folder/"CAD回读"/"report.json")
        problems=[(row["id"],row.get("error")) for row in proof if row.get("error")]
        need(p.returncode==0 and not problems and len(proof)==len(items),f"部分图纸失败 {problems}")
        import shutil
        for row in proof:
            key=row["id"]
            paper,tags,rec=expected[key]
            path=folder/"CAD回读"/key
            check=verify(path/(key+".dxf"),{"dimensions":rec["dimensions"],"counts":rec["counts"]})
            if tags:
                verify_table(path/(key+".dxf"),tags,paper.k)
            need(row["dwg_reopened"] and row["source_unchanged"],"未通过独立 DWG 校核")
            for ext in (".pdf",".dwg"):
                shutil.copyfile(path/(key+ext),drawings/key/(key+ext))
            evidence[key]["dwg_reopened"]=True
            evidence[key]["page_mm"]=row["pages"][0]["page_mm"]
    write(folder/"sheet-proof.json",evidence)
    return dict(count=len(items),assembly_rows=table_count,rows=evidence)
