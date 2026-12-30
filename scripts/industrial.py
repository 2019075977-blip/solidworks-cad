"""Static engineering demonstrators. Geometry is exact for the stated simplifications."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import math,json,sys,argparse,os,subprocess
from model import need,number,load,write,code,nice
from solids import (gp_Ax2,gp_Pnt,gp_Dir,BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder,
    BRepAlgoAPI_Cut,BRepAlgoAPI_Common,BRepAlgoAPI_Fuse,boolean,solids,measure,bounds,
    clash_test,mesh,xde,step,read_step,body_props,close_box,volume)
from sizing import evaluate,save
from viewer import build_viewer
from bom import compute,csv_new,COLUMNS,step_occurrences
from bom_excel import export

BASE=Path(__file__).resolve().parent
STEEL="#637e96"
ACCENT="#17908e"
DARK="#304865"
GOLD="#d88139"
SILVER="#a1b4c4"


def box(size,origin=(0,0,0)):
    for t in size:number(t,True)
    return BRepPrimAPI_MakeBox(gp_Pnt(*origin),*size).Shape()


def cyl(axis,base,d,length):
    number(d,True)
    number(length,True)
    direction=[0,0,0]
    direction[axis]=1
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*base),gp_Dir(*direction)),d/2,length).Shape()


def cut(a,b):return boolean(BRepAlgoAPI_Cut,a,b)


def fuse(a,b):return boolean(BRepAlgoAPI_Fuse,a,b)


def drilled(size,holes):
    a=box(size)
    for i,(x,y,d) in enumerate(holes):
        need(min(x,y,size[0]-x,size[1]-y)>d/2,"安装孔与轮廓相交")
        need(all(math.hypot(x-u,y-v)>(d+h)/2 for u,v,h in holes[:i]),"孔相交")
        a=cut(a,cyl(2,(x,y,-1),d,size[2]+2))
    return a


def tube(axis,length,edge,wall,slot=None):
    """Local extents run from zero to size. Slot extrusion is a teaching section."""
    size=[edge]*3
    size[axis]=length
    solid=box(size)
    later=[i for i in range(3) if i!=axis]
    def subtract(u,v,du,dv):
        base=[-1.]*3
        dims=[length+2]*3
        base[later[0]],base[later[1]]=u,v
        dims[later[0]],dims[later[1]]=du,dv
        return cut(solid,box(dims,base))
    if not slot:
        need(2*wall<edge,"壁厚超限")
        solid=subtract(wall,wall,edge-2*wall,edge-2*wall)
        area=edge**2-(edge-2*wall)**2
    else:
        mouth,width,depth=slot
        need(0<mouth<width and 2*depth+width<edge,"槽宽或槽深无效")
        void=edge-2*depth-2*wall
        need(void>0,"中空孔宽不足")
        solid=subtract((edge-void)/2,(edge-void)/2,void,void)
        for swap in (False,True):
            for flip in (False,True):
                for w,d,y in [(mouth,depth/2+1,-1),(width,depth/2,depth/2)]:
                    u=(edge-w)/2
                    v=edge-y-d if flip else y
                    solid=subtract(v,u,d,w) if swap else subtract(u,v,w,d)
        area=edge**2-void**2-2*depth*(mouth+width)
    return solid,size,area*length


def cover_shape(c):
    t,r,L,w,h=[number(c[k],True) for k in ("thickness","inside_radius","length","outside_width","leg")]
    b=r+t
    need(h>b and w>2*b,"罩壳空间不足")
    body=box((L,w-2*b,t),(0,b,h-t))
    for right in (False,True):
        y=w-b if right else b
        pos=y if right else 0
        a=cut(cyl(0,(0,y,h-b),2*b,L),cyl(0,(-1,y,h-b),2*r,L+2))
        elbow=boolean(BRepAlgoAPI_Common,a,box((L,b,b),(0,pos,h-b)))
        body=fuse(body,elbow)
        body=fuse(body,box((L,t,h-b),(0,w-t if right else 0,0)))
    expected=L*(t*(2*(h-b)+w-2*b)+math.pi/2*(b*b-r*r))
    return body,(L,w,h),expected


class Machine:
    def __init__(self,job,config):
        self.job=job
        self.prefix=code(job["project"]).split("-")[0]
        self.parts={}
        self.shapes={}
        self.items=[]
        self.seq=Counter()
        self.movements={}
        self.raw=config
        self.shop=job["shop"]
        self.calcs={}
        self.welds=[]
        self.cuts=[]
        self.release=[]
        self.stroke=number(job.get("stroke_mm",0))
        self.L,self.W,self.H,self.t,self.wall=(number(job["frame"][f],True) for f in ("length","width","height","tube","wall"))
        need(self.t*2<min(self.L,self.W,self.H),"框架截面大于外形")
        self.z=self.H+number(job["deck_mm"],True)
        self.Y=self.W/2
        fn={"frame":self.frame,"profile":self.frame,"pusher":self.pusher,
            "conveyor":self.conveyor,"fixture":self.fixture,"servo":self.servo}
        kind=job["kind"]
        need(kind in fn,"未知设备类型")
        fn[kind]()
        self.release+=["示例输入仅用于工程验证，未完成客户签审和风险评估。",
                       "未建全部螺钉、线缆、阀组、气管、传感器及安全回路。采购件按简化外形占位，需替换厂商模型。",
                       "复核地脚、整体稳定、型材承载、接头刚度、维护空间、刀具可达性、夹伤区和防护联锁。"]

    def add(self,seq,name,shape,size,at,expected=None,kind="box",color=STEEL,source="自制",
            material=None,heat=None,finish=None,density=None,note="",holes=None,axis=None,move=None):
        ident=f"{self.prefix}-{seq:03d}"
        if ident not in self.parts:
            bodies=list(solids(shape))
            need(len(bodies)==1,f"{ident} 应为完整单体")
            body=bodies[0]
            proof=measure(body,expected,1)
            need(close_box(size,proof["span_mm"]),f"{ident} 外形不符")
            self.shapes[ident]=body
            std=source!="自制"
            material=material or ("待定" if std else self.shop["material"])
            heat=heat or ("按供应商样本" if std else self.shop["heat"])
            finish=finish or ("按供应商样本" if std else self.shop["finish"])
            density=density if density is not None else (None if std else self.shop["density_kg_m3"])
            self.parts[ident]=dict(id=ident,name=name,type="imported",color=color,width=size[0],height=size[1],
                length=size[2],volume=proof["volume_mm3"],material=material,density_kg_m3=density,
                bore=0,holes=holes or [],cuts=holes or [],scale="1:1",construction=kind,axis=axis,
                source={"bom":{"source":source,"revision":self.job["revision"],"material_standard":"待核",
                 "heat":heat,"finish":finish,"note":note}},bbox=list(size),note=note)
        else:
            need(self.parts[ident]["bbox"]==list(size) and self.parts[ident]["name"]==name,"同号不同件")
        self.seq[ident]+=1
        tag=ident+f"-{self.seq[ident]:02d}"
        self.items.append(dict(tag=tag,part=ident,xyz=list(at),angle=0,
             explode=[0,0,25+seq*6] if seq>3 else [0,0,-35 if seq==3 else 0]))
        if move:
            self.movements[tag]=move
        return ident

    def frame(self):
        l,w,h,t=self.L,self.W,self.H,self.t
        alu=self.job["kind"]=="profile"
        slot=[self.job[n] for n in ("slot_mouth","slot_width","slot_depth")] if alu else None
        for n,axis,length,positions,label in [
            (1,0,l,[(0,y,z) for y in (0,w-t) for z in (0,h-t)],"纵梁"),
            (2,1,w-2*t,[(x,t,z) for x in (0,l-t) for z in (0,h-t)],"横梁"),
            (3,2,h-2*t,[(x,y,t) for x in (0,l-t) for y in (0,w-t)],"立柱")]:
            shape,size,v=tube(axis,length,t,self.wall,slot)
            for xyz in positions:
                key=self.add(n,label,shape,size,xyz,v,"slot" if alu else "tube",
                    color=("#85a8b6" if alu else DARK),material="6063-T5" if alu else None,
                    density=2700 if alu else None,heat="供货状态" if alu else None,
                    finish="阳极氧化" if alu else None,axis=axis,
                    note="教学槽型截面，采购前按供应商截面重核" if alu else f"方管 {nice(t)}×{nice(t)}×{nice(self.wall)}，两端直切")
            self.cuts.append([key,label,length,len(positions),length*len(positions)])
        if not alu:
            self.welds=[["W1","立柱端面与纵梁接触处",8,self.shop["weld_leg_mm"],"四周角焊示意，复核热变形"],
                        ["W2","横梁端面与纵梁内侧",8,self.shop["weld_leg_mm"],"先点固再对称焊，按经批准焊接工艺"]]
        else:
            self.release.append("铝型材为计算用槽型截面，角件、端盖、螺母与实际库截面未指定。")

    def plate(self,n,name,at,size,holes=None,**kwargs):
        holes=holes or []
        solid=drilled(size,holes)
        volume=(size[0]*size[1]-sum(math.pi*d**2/4 for x,y,d in holes))*size[2]
        self.add(n,name,solid,size,at,volume,"plate",holes=holes,**kwargs)

    def pusher(self):
        self.frame()
        self.calcs={"cylinder":dict(self.raw["cylinder"],stroke_mm=self.stroke)}
        c=evaluate(dict(id="P",cylinder=self.calcs["cylinder"]))["cylinder"]
        need(all(c["checks"].values()),"气缸初选不满足")
        d=c["values"]["bore_mm"]
        rod=c["values"]["assumed_rod_mm"]
        y,z=self.Y,self.z
        need(self.L>=420+self.stroke and self.W>=260 and 0<self.stroke<=180,"行程、台面或导轨预留不足")
        need(d==40 and rod==16,"本演示安装接口按 Ø40/16 设计，改规格需要重算外形及支承")
        deck=(self.L,self.W,self.job["deck_mm"])
        mount=[[x,b,9.] for x in [112,246] for b in [y-38,y+38]]
        self.plate(4,"工作台板",(0,0,self.H),deck,mount,color=SILVER,note="4-Ø9 通孔，装配前复核机架找平")
        # Two U saddles, bolted through the deck. Diameter 52 is an envelope.
        for x in (112,246):
            size=(36,96,70)
            support=cut(drilled(size,[[18,10,9],[18,86,9]]),cyl(0,(-1,48,70),52,38))
            self.add(5,"缸体托座",support,size,(x-18,y-48,z),kind="saddle",color=ACCENT,
                 holes=[[18,10,9],[18,86,9]],note="半圆支承槽 R26，配对台板装夹加工")
        body=cut(cyl(0,(0,0,0),52,250),cyl(0,(-1,0,0),17,252))
        self.add(6,"气缸包络",body,(250,52,52),(50,y,z+70),kind="hollow",color=ACCENT,
                 source="外购占位",axis=0,note=f"名义缸径 {nice(d)}，行程 {nice(self.stroke)}，外径 52 是占位尺寸")
        self.add(7,"推杆包络",cyl(0,(0,0,0),rod,235),(235,rod,rod),(95,y,z+70),
                 kind="shaft",source="随气缸",axis=0,color=GOLD,move=[self.stroke,0,0],note="与气缸同套，不重复采购")
        self.plate(8,"推料板",(330,y-60,z+15),(12,120,90),color=GOLD,move=[self.stroke,0,0],
                   note="推杆连接及滑块紧固接口依选型确认")
        cover=self.job["cover"]
        roof,dims,v=cover_shape(cover)
        need(dims[0]+20<=325 and dims[1]<self.W and dims[2]-cover["thickness"]>105,"罩壳干涉或超出工作台")
        self.add(9,"折弯外罩",roof,dims,(20,y-dims[1]/2,z),v,"cover",color="#8caaaf",material=cover["material"],
                 heat=cover["heat"],finish=cover["finish"],note="按两折 U 形展开图试折，固定和开口待确认")
        for yy in (y-55,y+40):
            size=(self.L-355,15,15)
            self.add(10,"直线导轨包络",box(size),size,(325,yy,z),kind="rail",color=STEEL,source="外购占位",
                     note="导轨和滑块外形合并占位，需按载荷与寿命选型")
        self.welds.append(["W3","台板与上框焊接示意",1,self.shop["weld_leg_mm"],"实际焊段形式及顺序须另行批准"])
        self.release.append("气缸及导轨仅作接口包络，托座压板、杆端接头、滑块、限位和紧固件待选型。罩壳不能当作安全防护。")

    def fixture(self):
        self.calcs={"clamp":self.raw["clamp"]}
        c=evaluate(dict(id="J",clamp=self.calcs["clamp"]))["clamp"]
        need(c["values"]["bore_mm"]==50 and self.stroke>0,"夹具演示使用 Ø50 的气缸初筛包络")
        # Three supports, two side stops and one end stop around a 200 x 120 workpiece.
        self.plate(1,"夹具底板",(0,0,0),(360,260,16),[[20,20,13],[340,20,13],[20,240,13],[340,240,13]],color=DARK)
        for x,y in ((100,90),(260,90),(180,166)):
            self.add(2,"支承垫",cyl(2,(0,0,0),24,16),(24,24,16),(x,y,16),kind="shaft",axis=2,
                    material="45 钢",heat="热处理参数待核",finish="磨削，防锈",color=GOLD)
        for x in (100,260):
            self.plate(3,"侧向挡块",(x-12,50,16),(24,20,25),color=ACCENT)
        self.plate(4,"端部挡块",(60,118,16),(20,24,25),color=ACCENT)
        self.plate(5,"工件占位",(80,70,32),(200,120,10),color=SILVER,source="工件不采购",note="定位面仅示意")
        for x in (100,260):
            self.plate(6,"夹紧立座",(x-22,198,16),(44,32,48),color=STEEL)
            self.add(7,"压臂工作包络",box((28,80,12)),(28,80,12),(x-14,145,64+self.stroke),kind="lever",
                     source="外购占位",color=GOLD,move=[0,0,-self.stroke],note="仅建压紧端等效竖向包络，未建气缸连杆")
            self.add(8,"压头",cyl(2,(0,0,0),18,22),(18,18,22),(x,155,42+self.stroke),
                    kind="shaft",axis=2,color=GOLD,move=[0,0,-self.stroke],source="随夹具")
        self.welds=[["W1","压紧立座与底板",2,4,"外侧四周角焊示例，焊后复核定位面"]]
        self.release.append("夹具演示只表达 3-2-1 定位与压头直线包络。避让步骤、压臂实际转动、焊接工艺、压板挠度和失压保持待验证。")

    def servo(self):
        self.calcs={key:self.raw[key] for key in ("servo","guide","screw")}
        length=self.L
        need(0<self.stroke<=length-240,"模组行程超出导向范围")
        self.plate(1,"模组底板",(0,0,0),(length,180,16),color=DARK)
        for y in (14,146):
            self.add(2,"导向组件",box((length-100,20,36)),(length-100,20,36),(60,y,16),kind="rail",source="外购占位",color=ACCENT)
        self.add(3,"滚珠丝杆包络",cyl(0,(0,0,0),16,length-120),(length-120,16,16),(60,90,34),
                 kind="shaft",axis=0,source="外购占位",note="公称导程 10，沟槽、预紧和支承按样本复核")
        self.plate(4,"移动台板",(100,10,52),(120,160,16),color=GOLD,move=[self.stroke,0,0])
        self.add(5,"伺服外形",box((95,60,60)),(95,60,60),(-35,60,16),kind="drive",source="外购占位")
        nut=cut(cyl(0,(0,0,0),36,55),cyl(0,(-1,0,0),16.4,57))
        self.add(6,"螺母包络",nut,(55,36,36),(120,90,34),kind="hollow",axis=0,source="随丝杆",move=[self.stroke,0,0])
        self.release.append("行程为直线几何范围。丝杆、轴承、联轴器和伺服接口不代表制造商实体，未核伺服控制与制动。")

    def conveyor(self):
        self.calcs={k:self.raw[k] for k in ("motor","bearing","belt")}
        D=number(self.job["roller_d_mm"],True)
        need(D==self.raw["motor"]["roller_d_mm"] and self.L>3*D,"辊径与电机输入不一致或机身太短")
        for y in (0,self.W-16):
            self.plate(1,"输送侧板",(0,y,0),(self.L,16,110),color=DARK)
        for x in (D,self.L-D):
            self.add(2,"输送辊筒",cyl(1,(0,0,0),D,self.W-32),(D,self.W-32,D),(x,16,55),
                     kind="shaft",axis=1,color=GOLD,source="外购占位")
        self.add(3,"带面包络",box((self.L-D*2,self.W-48,3)),(self.L-D*2,self.W-48,3),(D,24,55+D/2),
                 kind="belt",source="外购占位",color=ACCENT,note="只示上行承载段，非整带长度")
        self.release.append("同步带选型为独立传动示例，不等同于输送面带。回程、轴承座、张紧和电机支架待设计。")


def config(path,kind=None):
    doc=load(path)
    if "templates" in doc:
        matches=[item for item in doc["templates"] if item["kind"]==kind]
        need(len(matches)==1,"请指定模板名 frame/profile/fixture/servo/conveyor")
        job={**doc["common"],**matches[0]}
    else:
        job=doc
    source=path.parent/job["sizing"]
    return job,load(source)


def build_project(job,config,dest,drawings="off",excel=False):
    dest.mkdir(parents=True,exist_ok=False)
    stable=deepcopy(job)
    stable["sizing"]="loads.json"
    write(dest/"project.json",stable)
    write(dest/"loads.json",config)
    machine=Machine(job,config)
    ident=job["project"]
    plan=dict(project=ident,title=job["title"],revision=job["revision"],units="mm",parts=list(machine.parts.values()),
              items=machine.items,demo=True,assembly={"scale":"1:1"},checks=[],standards=["GB/T 14665-2012","GB/T 14692-2008"])
    report=dict(project=ident,models={},errors=[],release="HOLD",warnings=machine.release,steps=[])
    if machine.calcs:
        calcs=save(dict(id=ident,demo=True,**machine.calcs),dest/"calculation")
        report["sizing"]=calcs
        need(all(all(r["checks"].values()) for r in calcs.values()),"选型指标不满足，停止组件建模")
    if machine.movements:
        checkpoints=job["check_positions"]
        need(len(checkpoints)>=3 and checkpoints[0]==0 and checkpoints[-1]==1 and
             sorted(set(checkpoints))==checkpoints,"行程采样点须覆盖两端且有序")
    else:
        checkpoints=[0.]
    for f in checkpoints:
        items=deepcopy(machine.items)
        for inst in items:
            change=machine.movements.get(inst["tag"],(0,0,0))
            inst["xyz"]=[a+f*b for a,b in zip(inst["xyz"],change)]
        try:
            snapshot=clash_test(items,machine.shapes)
        except ValueError as exc:
            report["errors"].append(str(exc))
            report["steps"].append(dict(fraction=f,collision=getattr(exc,"collision",{})))
            write(dest/"report.json",report)
            raise
        report["steps"].append(dict(fraction=f,move_mm=f*machine.stroke,**snapshot))
    report["collision"]=report["steps"][0]
    modeldir=dest/"三维模型"
    modeldir.mkdir()
    pieces={k:(p,machine.shapes[k]) for k,p in machine.parts.items()}
    def export_shape(key,definitions,instances,vol):
        d,shape=xde(key,definitions,instances)
        actual=step(d,shape,modeldir/(key+".step"),vol,len(instances) or 1,bool(instances))
        readbody,_=read_step(modeldir/(key+".step"))
        actual.update(body_props(readbody,definitions[key][0]["density_kg_m3"] if not instances else None))
        actual.update(mesh(shape,modeldir/(key+".stl"),vol,bool(instances)))
        report["models"][key]=actual
    for key,(p,b) in pieces.items():
        export_shape(key,{key:(p,b)},[],p["volume"])
    desired=sum(machine.parts[i["part"]]["volume"] for i in machine.items)
    plan["assembly_volume"]=desired
    export_shape(ident,pieces,machine.items,desired)
    real=step_occurrences(modeldir/(ident+".step"))
    need(len(real)==len(machine.items),"总装组件层次错误")
    if all(p["density_kg_m3"] for p in plan["parts"]):
        report["models"][ident]["mass_kg"]=sum(report["models"][q["part"]]["mass_kg"] for q in machine.items)
    report["movements"]=machine.movements
    build_viewer(plan,modeldir,dest/"三维预览.html")
    if machine.cuts:
        csv_new(dest/"型材下料表.csv",["图号","名称","净长度 mm","数量","总净长 mm"],machine.cuts)
    if machine.welds:
        csv_new(dest/"焊缝清单.csv",["焊缝组","接头位置","接头数","焊脚示意 mm","待核"],machine.welds)
    if job.get("cover"):
        from laser import run
        report["flat"]=run(job["cover"],"unfold",dest/"罩壳展开")
    if drawings!="off":
        from shop_draw import build_drawings
        try:
            report["sheets"]=build_drawings(machine,plan,dest,drawings)
        except Exception as ex:
            report["errors"].append("图纸未通过 "+str(ex))
    # The industrial A2 assembly uses its own larger BOM grid. Standard A3
    # comparison is disabled here, replaced by the explicit readback below.
    report["bom"]=compute(plan,dest,report,grid=False)
    b=report["bom"]
    for p in b["rows"]:
        meta=machine.parts[p["id"]]
        if meta["construction"] in ("tube","slot"):
            p["spec"]=meta["note"]+"，净长 "+nice(meta["bbox"][meta["axis"]])
        if meta["construction"] in ("shaft","hollow"):
            size=meta["bbox"]
            diameter=size[(meta["axis"]+1)%3]
            p["spec"]="Ø"+nice(diameter)+" × "+nice(size[meta["axis"]])+" mm"
    if report.get("sheets") and report["sheets"].get("assembly_rows")==b["types"]:
        b["checked"].append("项目总图明细行已对照实测实例和图号")
    b["release_blockers"]+=machine.release
    folder=dest/"BOM"
    folder.mkdir()
    csv_new(folder/"BOM.csv",COLUMNS,[list(x.values()) for x in b["rows"]])
    csv_new(folder/"instances.csv",["实例","图号","X mm","Y mm","Z mm","绕 Z 角度 °"],b["instances"])
    write(folder/"BOM.json",b)
    need(load(folder/"BOM.json")==b,"BOM 文件回读失败")
    if excel:
        try:
            export(folder/"BOM.json",folder/"BOM.xlsx")
            report["excel"]="BOM/BOM.xlsx"
        except Exception as ex:
            report["errors"].append("Excel 导出失败 "+str(ex))
    write(dest/"report.json",report)
    summary=["# "+ident+"　"+job["title"],"","**HOLD　用于设计评审，未获采购、制造、接气或运行授权。**","",
             f'共 {b["types"]} 种、{b["quantity"]} 个模型实例。简化包络及工件占位参与碰撞检查，不直接计为采购件。',
             "总重量按缺密度即留空处理。下料净长未计锯缝与余量。","",
             "| 行程占比 | 位置 mm | 组件对 | 实体求交 | 干涉 |","|---:|---:|---:|---:|---:|"]
    summary += [f'| {r["fraction"]:.0%} | {r["move_mm"]:g} | {r["total_pairs"]} | {r["boolean_pairs"]} | {r["interferences"]} |' for r in report["steps"]]
    summary+=["","以上为离散位置的刚性几何检查，不能替代连续扫掠、动态仿真和机械风险评估。","",
              "## 已核对","",*["- "+v for v in b["checked"]],"","## 放行前需要补齐","",
              *["- "+v for v in b["release_blockers"]],*["- "+v for v in report["errors"]]]
    (dest/"项目核对单.md").write_text("\n".join(summary)+"\n",encoding="utf8")
    need(not report["errors"],str(report["errors"]))
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("input",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--template",choices=["frame","profile","servo","fixture","conveyor"])
    ap.add_argument("--drawings",choices=["off","dxf","cad"],default="dxf")
    ap.add_argument("--excel",action="store_true")
    args=ap.parse_args()
    import sw
    cad=sw.cad_script()
    if cad:
        sys.path.insert(0,str(cad.parent))
    job,raw=config(args.input.resolve(),args.template)
    result=build_project(job,raw,args.output.resolve(),args.drawings,args.excel)
    print(json.dumps({"id":job["project"],"types":result["bom"]["types"],"qty":result["bom"]["quantity"],
                      "checks":result["steps"],"release":"HOLD"},ensure_ascii=False))
