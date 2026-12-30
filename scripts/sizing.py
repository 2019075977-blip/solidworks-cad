"""Engineering first pass with explicit units. Never authorizes procurement."""
import argparse,json,math,csv
from pathlib import Path
from model import number,need,load,write,code

SOURCES={
 "气缸":"[SMC 气缸选型](https://www.smcworld.com/catalog/BEST-technical-data-en/pdf/AirCylinder-Select-Tech_en.pdf)",
 "电机":"[Oriental Motor 转矩及惯量](https://www.orientalmotor.com/technology/motor-sizing-calculations.html)",
 "轴承":"[SKF 基本额定寿命](https://cdn.skfmediahub.skf.com/api/public/0901d1968044b819/pdf_preview_medium/0901d1968044b819_pdf_preview_medium.pdf)",
 "导轨":"[THK 直线导轨额定寿命](https://www.thk.com/eu/en/products/LM_guide/selection/0007/)",
 "丝杆":"[THK 滚珠丝杆和扭矩](https://tech.thk.com/en/products/pdf/en_b15_006.pdf)",
 "转速":"[THK 允许转速](https://www.thk.com/us/en/products/faq/ball_screw/-/0031/modal.html)",
 "同步带":"[Gates 同步带设计手册](https://www.gates.com/content/dam/documents-library/catalogs/industrial-timing-belt-design-manual-kr.pdf)"
}


def evaluate(data):
    heads={"cylinder","clamp","motor","servo","bearing","guide","screw","belt"}
    need(set(data)<=(heads|{"id","demo"}) and bool(set(data)&heads),"需要已知选型项")
    code(data["id"])
    results={}
    free={"return_N","process_N","mu","rest_s","hold_Nm","constant_s","load_Nm","reflected_kg_m2","accel_m_s2"}
    def validate(group):
        source=data[group]
        for k,v in source.items():
            if k=="kind":
                need(v in ("ball","roller"),"未提供有效滚动体类别")
                continue
            if isinstance(v,list):
                need(v and sorted(set(v))==v,"候选表需严格递增")
                for t in v:number(t,True)
            elif k in free:
                need(number(v)>=0,"演示只处理非负输入")
            else:
                number(v,True)
            if k in ("efficiency","mechanical_eff") or (k=="load_factor" and group!="screw"):
                need(v<=1,"效率或负载率不能超过 1")
            if k in ("reserve","service_factor") or k=="load_factor" and group=="screw":
                need(v>=1,"储备或载荷修正系数应不小于 1")
        return source
    def result(key,title,eq,vals,notes,criteria):
        need(all(type(n) in (int,float) and math.isfinite(n) for n in vals.values()),"计算结果异常")
        results[key]=dict(title=title,formula=eq,values=vals,checks=criteria,limitations=notes,
                           status="仅初筛，待核" if all(criteria.values()) else "初筛不通过")
    if "cylinder" in data:
        p=validate("cylinder")
        need(0<p["rod_ratio"]<1,"活塞杆比值必须小于1")
        resistance=p["mass_kg"]*(9.80665*p["mu"]+p["accel_m_s2"])+p["process_N"]
        force=resistance*p["reserve"]
        rated=p["pressure_MPa"]*p["load_factor"]
        ratio=p["rod_ratio"]
        D=math.sqrt(4*max(force,p["return_N"]*p["reserve"]/(1-ratio**2))/(math.pi*rated))
        bore=next((x for x in p["bores_mm"] if x>=D),0)
        available=math.pi*bore**2/4*rated
        result("cylinder","水平推料气缸","F = m(μg+a)+F工艺，F需 = F·储备，D ≥ √(4F需/(πpη))，回程按环形面积另核",
            dict(resistance_N=resistance,required_N=force,min_d_mm=D,bore_mm=bore,
                 assumed_rod_mm=bore*ratio,usable_extend_N=available,usable_retract_N=available*(1-ratio**2),
                 stroke_mm=p["stroke_mm"],travel_s=p["stroke_mm"]/p["speed_mm_s"]),
            "只算有外部导向的水平推力。缸杆比暂估。按样本核杆径、端压差、背压、整程最小压力、压杆稳定、缓冲、速度、节拍、阀管流量和失压保护。",
            {"伸出":available>=force,"回程":available*(1-ratio**2)>=p["return_N"]*p["reserve"]})
    if "clamp" in data:
        p=validate("clamp")
        need(int(p["clamps"])==p["clamps"],"夹紧点须为整数")
        fn=p["resist_N"]*p["reserve"]/(p["friction"]*p["clamps"])
        fc=fn/(p["lever_ratio"]*p["mechanical_eff"])
        pu=p["pressure_MPa"]*p["load_factor"]
        need_d=math.sqrt(4*fc/(math.pi*pu))
        d=next((x for x in p["bores_mm"] if x>=need_d),0)
        cap=pu*math.pi*d*d/4
        result("clamp","夹紧机构","N单点 = F扰动·储备/(μ·夹紧点数)，F缸 = N单点/(力臂比·机构效率)",
               dict(normal_each_N=fn,cylinder_each_N=fc,min_d_mm=need_d,bore_mm=d,usable_N=cap),
               "假设载荷均分且仅用摩擦抵抗水平滑动。必须独立核翻转力矩、支承刚度、焊接变形和断气保持。不得以摩擦力代替定位元件。",
               {"推力":fc<=cap})
    if "motor" in data:
        p=validate("motor")
        radius=p["roller_d_mm"]*.0005
        omega=p["speed_m_s"]/radius*p["reduction"]
        torque=p["force_N"]*radius*p["reserve"]/(p["reduction"]*p["efficiency"])
        power=torque*omega
        rating=next((q for q in p["motor_ratings_W"] if q>=power),0)
        result("motor","输送电机与减速比","ω = vi/r，T = FrK/(iη)，P = Tω，n = 60ω/(2π)",
               dict(motor_rpm=omega*30/math.pi,min_continuous_Nm=torque,min_W=power,candidate_W=rating),
               "恒速段初筛。复核减速机许用转矩、径向力、启停惯量、堵转、实际转速转矩曲线和热负荷。",
               {"额定功率":rating>=power})
    if "servo" in data:
        p=validate("servo")
        w=p["rpm"]*math.pi/30
        J=p["inertia_kg_m2"]+p["reflected_kg_m2"]
        ta,tc,td,tr=(p[k] for k in ("accel_s","constant_s","decel_s","rest_s"))
        T=p["load_Nm"]
        t1,t3=T+J*w/ta,T-J*w/td
        rms=math.sqrt((t1*t1*ta+T*T*tc+t3*t3*td+p["hold_Nm"]**2*tr)/(ta+tc+td+tr))
        peak=max(abs(t1),abs(t3),T,p["hold_Nm"])
        result("servo","伺服加减速","T加 = T载 + Jω/t加，T减 = T载 − Jω/t减，T均方根 = √(ΣTi²ti/Σti)",
            dict(peak_Nm=peak,rms_Nm=rms,min_peak_Nm=peak*p["reserve"],min_rated_Nm=rms*p["reserve"],
                 inertia_ratio=p["reflected_kg_m2"]/p["inertia_kg_m2"],cycle_s=ta+tc+td+tr),
            "只给定额下限。按实际速度下的连续区与峰值区、允许持续时间、惯量比、制动能量、驱动器和安全制动要求选型。",{"循环时间为正":ta+tc+td+tr>0})
    if "bearing" in data:
        p=validate("bearing")
        a=3 if p["kind"]=="ball" else 10/3
        h=(p["dynamic_N"]/p["equivalent_N"])**a*1e6/(60*p["rpm"])
        C=p["equivalent_N"]*(60*p["rpm"]*p["target_h"]/1e6)**(1/a)
        result("bearing","滚动轴承基本寿命","L10h = 10⁶(C/P)^p/(60n)，球取 3，滚子取 10/3",
            dict(L10h=h,minimum_C_N=C,static_factor=p["static_N"]/p["static_load_N"]),
            "等效载荷应先按实际支反力、方向和厂家 X/Y 系数求出。核对静安全系数、润滑、温度、污染、配合和允许转速。",
            {"目标寿命":h>=p["target_h"]})
    if "guide" in data:
        p=validate("guide")
        ref=p["reference_km"]
        need(ref in (50,100),"必须指定额定载荷按 50 或 100 km 定义")
        a=3 if p["kind"]=="ball" else 10/3
        load=p["block_load_N"]*p["service_factor"]
        life=ref*(p["dynamic_N"]/load)**a
        result("guide","直线导轨寿命","L10 = 基准里程·(C/(fw·P单滑块))^p",
            dict(L10_km=life,min_C_N=load*(p["target_km"]/ref)**(1/a),static_factor=p["static_N"]/p["peak_load_N"]),
            "额定动载荷和基准里程必须来自同一目录。输入取最不利滑块合成载荷。核查三向力矩、预紧、安装精度、短行程和润滑。",
            {"额定里程":life>=p["target_km"]})
    if "screw" in data:
        p=validate("screw")
        lead=p["lead_mm"]
        rpm=60*p["speed_mm_s"]/lead
        T=p["thrust_N"]*lead*p["reserve"]/(2000*math.pi*p["efficiency"])
        life=1e6*(p["dynamic_N"]/(p["equivalent_N"]*p["load_factor"]))**3
        result("screw","滚珠丝杆","n = 60v/导程，T = F·导程·K/(2000πη)，L10 = 10⁶(C/(fw·P))³",
               dict(screw_rpm=rpm,torque_Nm=T,L10_rev=life,travel_km=life*lead/1e6),
               "临界转速和许用轴向力在本算例中为给定限值，非现场验证值。须按支撑形式、压杆失稳、DN、支承轴承、加速度、预紧和定位精度复核。",
               {"转速":rpm<=min(p["critical_rpm"],p["limit_rpm"]),"轴向力":p["thrust_N"]*p["reserve"]<=p["allowable_axial_N"]})
    if "belt" in data:
        p=validate("belt")
        small,large=p["teeth_small"],p["teeth_large"]
        need(small<=large and all(isinstance(q,int) for q in (small,large,*p["available_teeth"])),"带轮齿数错误")
        pitch,c=p["pitch_mm"],p["center_mm"]
        d,D=pitch*small/math.pi,pitch*large/math.pi
        need(2*c>D+d,"带轮中心距过短")
        def belt_length(a):
            alpha=math.asin((D-d)/(2*a))
            return 2*a*math.cos(alpha)+(D+d)*math.pi/2+(D-d)*alpha
        target=belt_length(c)
        n=min(p["available_teeth"],key=lambda x:abs(x*pitch-target))
        lo,hi=(D+d)/2,n*pitch/2
        need(hi>lo and belt_length(lo)<=n*pitch,"带长无法装入")
        for _ in range(72):
            mid=(lo+hi)/2
            if belt_length(mid)<n*pitch:lo=mid
            else:hi=mid
        b=2*math.acos((D-d)/(2*hi))
        result("belt","开式同步带几何","节径 = 齿数·节距/π，带长 = 两段公切线长度 + 两轮包角弧长，以候选带长反解中心距",
            dict(pitch_small_mm=d,pitch_large_mm=D,length_target_mm=target,candidate_teeth=n,
                 length_actual_mm=n*pitch,center_actual_mm=hi,wrap_small_deg=math.degrees(b),
                 engaged_teeth=small*b/(2*math.pi),rpm_out=p["driver_rpm"]*small/large,
                 rated_required_W=p["power_W"]*p["service_factor"]),
            "没有给出带宽就不得宣称可下单。核实齿形、许用功率与啮合修正系数、轴载荷、预紧、护罩和张紧余量。",
            {"可调中心距":abs(hi-c)<=p["adjustment_mm"]})
    return results


def save(data,folder):
    results=evaluate(data)
    folder.mkdir(parents=True,exist_ok=False)
    write(folder/"inputs.json",data)
    write(folder/"summary.json",results)
    need(load(folder/"summary.json")==results,"结果回读失败")
    lines=["# "+data["id"]+"　标准件初选计算书","","**用途**　示例初筛。尚未核实制造商具体型号、额定曲线、耐久工况与安全回路，不得作为采购或投产凭证。",
        "","单位见参数名。示例候选规格、载荷、压力和储备系数均为输入假设。压力采用最低有效压差，1 MPa = 1 N/mm²。单独复算负载系数与项目储备，防止无依据重复折减。"]
    for key,r in results.items():
        lines+=["","## "+r["title"],"",r["formula"],"", "输入采用 "+ "，".join(f"{k} = {v}" for k,v in data[key].items())+"。",
                "","| 结果及单位 | 数值 |","|---|---:|"]
        lines += [f"| {k} | {v:.7g} |" for k,v in r["values"].items()]
        lines+=["","检查结果为 "+"，".join(k+("满足" if v else "不满足") for k,v in r["checks"].items())+"。"+r["status"]+"。", "",r["limitations"]]
    lines+=["","## 资料入口","",*["- "+s for s in SOURCES.values()]]
    (folder/"选型计算书.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    results=save(load(args.input),args.folder)
    print(json.dumps(results,ensure_ascii=False,indent=2))
    if any(not all(v["checks"].values()) for v in results.values()):
        raise SystemExit(2)
