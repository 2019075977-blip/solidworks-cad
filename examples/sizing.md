# CALC-01　标准件初选计算书

**用途**　示例初筛。尚未核实制造商具体型号、额定曲线、耐久工况与安全回路，不得作为采购或投产凭证。

单位见参数名。示例候选规格、载荷、压力和储备系数均为输入假设。压力采用最低有效压差，1 MPa = 1 N/mm²。单独复算负载系数与项目储备，防止无依据重复折减。

## 水平推料气缸

F = m(μg+a)+F工艺，F需 = F·储备，D ≥ √(4F需/(πpη))，回程按环形面积另核

输入采用 mass_kg = 12，mu = 0.22，accel_m_s2 = 1.5，process_N = 120，return_N = 45，pressure_MPa = 0.5，load_factor = 0.5，reserve = 1.4，rod_ratio = 0.4，stroke_mm = 160，speed_mm_s = 250，bores_mm = [20, 25, 32, 40, 50, 63, 80, 100]。

| 结果及单位 | 数值 |
|---|---:|
| resistance_N | 163.8896 |
| required_N | 229.4454 |
| min_d_mm | 34.18414 |
| bore_mm | 40 |
| assumed_rod_mm | 16 |
| usable_extend_N | 314.1593 |
| usable_retract_N | 263.8938 |
| stroke_mm | 160 |
| travel_s | 0.64 |

检查结果为 伸出满足，回程满足。仅初筛，待核。

只算有外部导向的水平推力。缸杆比暂估。按样本核杆径、端压差、背压、整程最小压力、压杆稳定、缓冲、速度、节拍、阀管流量和失压保护。

## 夹紧机构

N单点 = F扰动·储备/(μ·夹紧点数)，F缸 = N单点/(力臂比·机构效率)

输入采用 resist_N = 130，friction = 0.25，clamps = 2，lever_ratio = 1.5，mechanical_eff = 0.85，reserve = 1.7，pressure_MPa = 0.5，load_factor = 0.5，bores_mm = [25, 32, 40, 50, 63, 80, 100]。

| 结果及单位 | 数值 |
|---|---:|
| normal_each_N | 442 |
| cylinder_each_N | 346.6667 |
| min_d_mm | 42.01855 |
| bore_mm | 50 |
| usable_N | 490.8739 |

检查结果为 推力满足。仅初筛，待核。

假设载荷均分且仅用摩擦抵抗水平滑动。必须独立核翻转力矩、支承刚度、焊接变形和断气保持。不得以摩擦力代替定位元件。

## 输送电机与减速比

ω = vi/r，T = FrK/(iη)，P = Tω，n = 60ω/(2π)

输入采用 force_N = 420，speed_m_s = 0.25，roller_d_mm = 80，reduction = 12，efficiency = 0.86，reserve = 1.5，motor_ratings_W = [90, 120, 200, 400, 750, 1000]。

| 结果及单位 | 数值 |
|---|---:|
| motor_rpm | 716.1972 |
| min_continuous_Nm | 2.44186 |
| min_W | 183.1395 |
| candidate_W | 200 |

检查结果为 额定功率满足。仅初筛，待核。

恒速段初筛。复核减速机许用转矩、径向力、启停惯量、堵转、实际转速转矩曲线和热负荷。

## 伺服加减速

T加 = T载 + Jω/t加，T减 = T载 − Jω/t减，T均方根 = √(ΣTi²ti/Σti)

输入采用 inertia_kg_m2 = 0.00045，reflected_kg_m2 = 0.0007，rpm = 1500，load_Nm = 0.85，accel_s = 0.25，constant_s = 0.8，decel_s = 0.25，rest_s = 0.7，hold_Nm = 0.2，reserve = 1.35。

| 结果及单位 | 数值 |
|---|---:|
| peak_Nm | 1.572566 |
| rms_Nm | 0.7836776 |
| min_peak_Nm | 2.122965 |
| min_rated_Nm | 1.057965 |
| inertia_ratio | 1.555556 |
| cycle_s | 2 |

检查结果为 循环时间为正满足。仅初筛，待核。

只给定额下限。按实际速度下的连续区与峰值区、允许持续时间、惯量比、制动能量、驱动器和安全制动要求选型。

## 滚动轴承基本寿命

L10h = 10⁶(C/P)^p/(60n)，球取 3，滚子取 10/3

输入采用 kind = ball，equivalent_N = 2100，dynamic_N = 21000，rpm = 1200，target_h = 12000，static_N = 11000，static_load_N = 2500。

| 结果及单位 | 数值 |
|---|---:|
| L10h | 13888.89 |
| minimum_C_N | 20001.25 |
| static_factor | 4.4 |

检查结果为 目标寿命满足。仅初筛，待核。

等效载荷应先按实际支反力、方向和厂家 X/Y 系数求出。核对静安全系数、润滑、温度、污染、配合和允许转速。

## 直线导轨寿命

L10 = 基准里程·(C/(fw·P单滑块))^p

输入采用 kind = ball，reference_km = 50，block_load_N = 1250，dynamic_N = 14000，service_factor = 1.5，static_N = 22000，peak_load_N = 2700，target_km = 10000。

| 结果及单位 | 数值 |
|---|---:|
| L10_km | 20813.75 |
| min_C_N | 10965.07 |
| static_factor | 8.148148 |

检查结果为 额定里程满足。仅初筛，待核。

额定动载荷和基准里程必须来自同一目录。输入取最不利滑块合成载荷。核查三向力矩、预紧、安装精度、短行程和润滑。

## 滚珠丝杆

n = 60v/导程，T = F·导程·K/(2000πη)，L10 = 10⁶(C/(fw·P))³

输入采用 lead_mm = 10，speed_mm_s = 250，thrust_N = 750，efficiency = 0.9，dynamic_N = 9200，equivalent_N = 1100，load_factor = 1.3，reserve = 1.4，limit_rpm = 3200，critical_rpm = 3600，allowable_axial_N = 3800。

| 结果及单位 | 数值 |
|---|---:|
| screw_rpm | 1500 |
| torque_Nm | 1.856808 |
| L10_rev | 2.662903e+08 |
| travel_km | 2662.903 |

检查结果为 转速满足，轴向力满足。仅初筛，待核。

临界转速和许用轴向力在本算例中为给定限值，非现场验证值。须按支撑形式、压杆失稳、DN、支承轴承、加速度、预紧和定位精度复核。

## 开式同步带几何

节径 = 齿数·节距/π，带长 = 两段公切线长度 + 两轮包角弧长，以候选带长反解中心距

输入采用 pitch_mm = 5，teeth_small = 20，teeth_large = 40，center_mm = 300，driver_rpm = 1000，power_W = 400，service_factor = 1.5，available_teeth = [144, 150, 155, 160, 165, 170]，adjustment_mm = 12。

| 结果及单位 | 数值 |
|---|---:|
| pitch_small_mm | 31.83099 |
| pitch_large_mm | 63.66198 |
| length_target_mm | 750.8445 |
| candidate_teeth | 150 |
| length_actual_mm | 750 |
| center_actual_mm | 299.5771 |
| wrap_small_deg | 173.9093 |
| engaged_teeth | 9.661627 |
| rpm_out | 500 |
| rated_required_W | 600 |

检查结果为 可调中心距满足。仅初筛，待核。

没有给出带宽就不得宣称可下单。核实齿形、许用功率与啮合修正系数、轴载荷、预紧、护罩和张紧余量。

## 资料入口

- [SMC 气缸选型](https://www.smcworld.com/catalog/BEST-technical-data-en/pdf/AirCylinder-Select-Tech_en.pdf)
- [Oriental Motor 转矩及惯量](https://www.orientalmotor.com/technology/motor-sizing-calculations.html)
- [SKF 基本额定寿命](https://cdn.skfmediahub.skf.com/api/public/0901d1968044b819/pdf_preview_medium/0901d1968044b819_pdf_preview_medium.pdf)
- [THK 直线导轨额定寿命](https://www.thk.com/eu/en/products/LM_guide/selection/0007/)
- [THK 滚珠丝杆和扭矩](https://tech.thk.com/en/products/pdf/en_b15_006.pdf)
- [THK 允许转速](https://www.thk.com/us/en/products/faq/ball_screw/-/0031/modal.html)
- [Gates 同步带设计手册](https://www.gates.com/content/dam/documents-library/catalogs/industrial-timing-belt-design-manual-kr.pdf)
