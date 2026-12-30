"""Millimetre project model shared by the SOLIDWORKS and Open CASCADE backends."""
from collections import Counter
from pathlib import Path
import csv
import json
import math
import re

EPS=1e-6
PALETTE=["#537b9f","#b2cddd","#dba760","#46988e","#bd7450","#8d88a2"]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, allowed, required=()):
    need(isinstance(obj,dict),f"需要对象，收到 {str(obj)[:120]}")
    extra=set(obj)-set(allowed)
    missing=set(required)-set(obj)
    need(not extra,f"未识别的输入字段 {sorted(extra)}")
    need(not missing,f"缺少输入字段 {sorted(missing)}")


def number(v, strictly_positive=False):
    need(type(v) in (int,float) and math.isfinite(v) and abs(v)<1e7
         and (not strictly_positive or v>EPS), f"数值无效 {v!r}")
    return float(v)


def vector(v, size=3, positive=False):
    need(isinstance(v,(tuple,list)) and len(v)==size,f"应有 {size} 个坐标或数值 {v}")
    return [number(a,positive) for a in v]


def string(s, allow_empty=False):
    need(isinstance(s,str) and len(s)<=160 and (allow_empty or s.strip()) and
         not any(ord(c)<32 for c in s), f"文本字段无效 {s!r}")
    return s.strip()


def code(s):
    need(re.fullmatch(r"[\w][\w\- .]{0,58}",string(s)) and not s.endswith((".", " "))
         and not re.fullmatch(r"(?i)(?:con|aux|prn|nul|com\d|lpt\d)(?:\..*)?",s),
         f"图号不适合做文件名 {s}")
    return s


def ratio(s):
    need(isinstance(s,str) and re.fullmatch(r"\d+(\.\d+)?:\d+(\.\d+)?",s),f"比例格式错误 {s}")
    a,b=map(float,s.split(":"))
    return number(a,True)/number(b,True)


def transform(x,y,angle):
    a=math.radians(angle)
    return x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)


def nice(v):
    return f"{v:.8f}".rstrip("0").rstrip(".")


def auto_scale(width,height,length):
    for r in ["10:1","5:1","2:1","1:1","1:2","1:5","1:10","1:20","1:50","1:100","1:200"]:
        k=ratio(r)
        if max(height,width)*k<=165 and (max(width,height)+length)*k<=225:
            return r
    return "1:500"


def part(raw,index):
    shape=raw.get("type")
    extras={"flange":{"outer_d","length","pcd","hole_d","count","start_deg"},
            "turned":{"sections"},"plate":{"size"}}
    need(shape in extras,"type 须为 flange、turned 或 plate")
    fields(raw, {"id","name","type","material","color","bore","holes","scale","min_wall","notes","density_kg_m3","bom"}|extras[shape],
           ["id","name","type"])
    ident=code(raw["id"])
    fields(raw.get("bom",{}),{"revision","source","material_standard","heat","finish","note"})
    for key,value in raw.get("bom",{}).items():
        string(value)
    name=string(raw["name"])
    color=raw.get("color",PALETTE[index%len(PALETTE)])
    need(isinstance(color,str) and re.fullmatch("#[0-9a-fA-F]{6}",color),f"颜色需为 #RRGGBB {ident}")
    bore=number(raw.get("bore",0))
    wall=number(raw.get("min_wall",0))
    need(bore>=0 and wall>=0,"中心孔直径及指定最小壁厚不能为负数")
    profiles=[]
    holes=[vector(h) for h in raw.get("holes",[])]
    need(len(holes)<=1500,"单个草图孔数过多，请拆分特征")
    if shape=="plate":
        width,height,length=vector(raw["size"],3,True)
        profiles.append({"diameter":0,"length":length,"offset":0})
    else:
        if shape=="flange":
            count=raw["count"]
            need(type(count) is int and 1<=count<=500, "分度孔数须为 1 到 500 的整数")
            pcd=number(raw["pcd"],True)
            hd=number(raw["hole_d"],True)
            start=number(raw.get("start_deg",90))
            section_list=[[raw["outer_d"],raw["length"]]]
            for i in range(count):
                angle=math.radians(start-i*360/count)
                holes.append([round(pcd*math.cos(angle)/2,10),round(pcd*math.sin(angle)/2,10),hd])
        else:
            section_list=raw["sections"]
            need(isinstance(section_list,list) and 1<=len(section_list)<=120,"回转段数量无效")
        length=0.0
        for s in section_list:
            dia,dz=vector(s,2,True)
            profiles.append(dict(diameter=dia,length=dz,offset=length))
            length+=dz
        width=height=max(t["diameter"] for t in profiles)
    cuts=([[0.0,0.0,bore]] if bore else [])+holes
    margin=[]
    for i,(x,y,d) in enumerate(cuts):
        number(d,True)
        if shape=="plate":
            margin.extend(((width-d)/2-abs(x),(height-d)/2-abs(y)))
        else:
            margin.append((min(p["diameter"] for p in profiles)-d)/2-math.hypot(x,y))
        for X,Y,D in cuts[:i]:
            margin.append(math.hypot(X-x,Y-y)-(d+D)/2)
    if margin:
        need(min(margin)>EPS, f"{ident} 孔与轮廓或其他孔相交或相切")
        need(min(margin)>=wall-EPS, f"{ident} 最小净距 {min(margin):g} mm 小于规定的 {wall:g} mm")
    net=width*height*length if shape=="plate" else sum(math.pi*p["diameter"]**2/4*p["length"] for p in profiles)
    net-=sum(math.pi*h[2]**2/4*length for h in cuts)
    need(net>EPS,"实体体积不为正")
    scale=raw.get("scale",auto_scale(width,height,length))
    ratio(scale)
    notes=raw.get("notes",[])
    need(isinstance(notes,list),"notes 应为文字数组")
    return dict(id=ident,name=name,type=shape,color=color,width=width,height=height,length=length,
                profiles=profiles,bore=bore,holes=holes,cuts=cuts,volume=net,scale=scale,
                density_kg_m3=number(raw["density_kg_m3"],True) if "density_kg_m3" in raw else None,
                min_web=min(margin) if margin else None,material=string(raw.get("material",""),True),
                notes=[string(n) for n in notes],source=raw)


def coord(item, p):
    x,y=transform(p[0],p[1],item["angle"])
    return x+item["xyz"][0], y+item["xyz"][1]


def instances(assembly, parts):
    fields(assembly,{"items","checks","scale","notes","axial_sheet"},["items"])
    entries=assembly["items"]
    need(isinstance(entries,list) and entries,"装配至少要有一个组件")
    seq=Counter()
    out=[]
    def place(ident,xyz,angle,move):
        seq[ident]+=1
        out.append(dict(part=ident,tag=f"{ident}-{seq[ident]:02d}",xyz=list(xyz),angle=angle,
                        explode=move))
    for row in entries:
        fields(row,{"part","xyz","angle","explode","pattern_from","z"},["part"])
        ident=row["part"]
        need(ident in parts,f"装配引用了未定义零件 {ident}")
        angle=number(row.get("angle",0))
        move=vector(row.get("explode",[0,0,0]))
        if "pattern_from" in row:
            parent=unique(out,row["pattern_from"])
            need("z" in row and "xyz" not in row,"随孔阵列需指定 z，不能再指定 xyz")
            pts=parts[parent["part"]]["holes"]
            need(pts,"随孔阵列未找到偏心孔")
            for h in pts:
                place(ident,(*coord(parent,h),number(row["z"])),angle,move)
        else:
            need("z" not in row,"普通组件请提供 xyz")
            place(ident,vector(row["xyz"]),angle,move)
    need(len(out)<=500,"展开后超过 500 个实例，请分装配处理")
    return out


def unique(items,name):
    matches=[i for i in items if i["part"]==name]
    need(len(matches)==1,f"{name} 应恰好有一个已放置实例")
    return matches[0]


def fitting(items,parts,rule):
    kind=rule.get("kind")
    if kind=="aligned_patterns":
        fields(rule,{"kind","a","b"},["a","b"])
        def table(name):
            ref=unique(items,name)
            return [coord(ref,h) for h in parts[name]["holes"]]
        a,b=table(rule["a"]),table(rule["b"])
        need(a and len(a)==len(b),"两侧孔数不同或没有孔")
        errors=[]
        for pt in a:
            closest=min(b,key=lambda x:math.dist(pt,x))
            errors.append(math.dist(pt,closest))
            b.remove(closest)
        need(max(errors)<EPS,"两个孔阵列不同轴")
        return f"{rule['a']} 与 {rule['b']} 的 {len(a)} 对孔同轴"
    need(kind in ("pin_clearance","bore_clearance"),f"未知装配检查 {kind}")
    fields(rule,{"kind","part","in","min","max"},["in","part"])
    target=unique(items,rule["in"])
    host=parts[target["part"]]
    holes=host["holes"] if kind=="pin_clearance" else [[0,0,host["bore"]]]
    pins=[i for i in items if i["part"]==rule["part"]]
    need(pins and len(pins)==len(holes),"配合件数量与孔数不同")
    low=number(rule.get("min",0))
    high=number(rule.get("max",1e6))
    need(0<=low<=high,"间隙范围无效")
    gap=[]
    available=list(holes)
    for i in pins:
        p=parts[i["part"]]
        need(p["type"]!="plate","配合检查只支持圆轴")
        center=i["xyz"][:2]
        h=min(available,key=lambda hole:math.dist(coord(target,hole),center))
        need(math.dist(coord(target,h),center)<EPS,"销轴与孔不同心")
        available.remove(h)
        z0=target["xyz"][2]-i["xyz"][2]
        z1=z0+host["length"]
        segments=[s for s in p["profiles"] if min(z1,s["offset"]+s["length"])-max(z0,s["offset"])>EPS]
        need(z0>=-EPS and z1<=p["length"]+EPS and segments,"轴向长度未完全覆盖被检通孔")
        for section in segments:
            delta=h[2]-section["diameter"]
            need(low-EPS<=delta<=high+EPS,f"{p['id']} 与 {host['id']} 的直径间隙 {delta:g} mm 超限")
            gap.append(delta)
    return f"{rule['part']} / {host['id']} 直径间隙 {nice(min(gap))}"+(f" 至 {nice(max(gap))}" if max(gap)-min(gap)>EPS else "")+" mm"


def normalize(data):
    fields(data,{"project","title","units","revision","projection","demo","parts","assembly","standards","iges"},
           ["project","title","units","parts"])
    need(data["units"]=="mm","输入必须统一换算为 mm")
    need(data.get("projection","first") in ("first","third"),"projection 应为 first 或 third")
    need(type(data.get("demo",False)) is bool,"demo 须为布尔值")
    need(isinstance(data["parts"],list) and data["parts"],"零件数组为空")
    project=code(data["project"])
    ids=set()
    parts={}
    for idx,raw in enumerate(data["parts"]):
        need(isinstance(raw,dict),"零件必须是对象")
        p=part(raw,idx)
        key=p["id"].casefold()
        need(key not in ids,f"图号重复 {key}")
        ids.add(key)
        parts[p["id"]]=p
    assembly=data.get("assembly")
    checks=[]
    items=[]
    if assembly is not None:
        need(project.casefold() not in ids,"总装图号不能与零件图号相同")
        items=instances(assembly,parts)
        checks=[fitting(items,parts,r) for r in assembly.get("checks",[])]
        ratio(assembly.get("scale","1:1"))
    standards=data.get("standards",[])
    need(isinstance(standards,list),"standards 应为数组")
    need(type(data.get("iges",False)) is bool,"iges 应为布尔值")
    return dict(schema=1,project=project,title=string(data["title"]),units="mm",iges=data.get("iges",False),
                revision=string(data.get("revision",""),True),projection=data.get("projection","first"),
                demo=data.get("demo",False),standards=[string(s) for s in standards],
                parts=list(parts.values()),items=items,checks=checks,assembly=assembly,
                assembly_volume=sum(parts[i["part"]]["volume"] for i in items))


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))


def write(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def size_text(p):
    if p["type"] in ("plate","imported"):
        return "×".join(nice(p[k]) for k in ("width","height","length"))
    return "Ø"+nice(p["width"])+" × "+nice(p["length"])


def bom(plan,out):
    qty=Counter(i["part"] for i in plan["items"])
    def safe(s):
        return "'"+s if isinstance(s,str) and s[:1] in ("=","+","-","@") else s
    with (out/"零件明细.csv").open("w",encoding="utf-8-sig",newline="") as fp:
        w=csv.writer(fp)
        w.writerow(["序号","图号","名称","装配数量" if qty else "列出数量","外形 mm","材料","单件体积 mm³","比例","版次","给定密度 kg/m³","理论单件质量 kg"])
        for i,p in enumerate(plan["parts"],1):
            w.writerow([i,p["id"],safe(p["name"]),qty[p["id"]] if qty else 1,size_text(p),safe(p["material"]),
                        round(p["volume"],3),p["scale"],safe(plan["revision"]),p["density_kg_m3"] or "",
                        round(p["density_kg_m3"]*p["volume"]/1e9,9) if p["density_kg_m3"] else ""])
