# 工程交付任务

先读 [快速卡](quickstart.md) 和 [BOM 核对](bom.md)。按目标选择下面的固定任务。仅改参数文件时保留样例副本。每次输出建独立目录。图纸以 mm 为单位，工程图均需逐张检查。执行器只用于未覆盖任务和经过审批的现场代码。

## AutoCAD

- `scripts/quick.py plate` 生成四个对称孔、板厚投影、中心线、隐藏线和原生尺寸。`flange` 为偶数均布孔。默认新建输出和输入快照。`--check` 生成任务并预检，`c06` 同时提供可独立复核的 DXF。
- `scripts/dxf_ops.py` 操作明确的简单几何。使用 `assets/radial.json` 演示半径和直径，测量点与目标半径及弧段匹配。`verify_dxf.py` 校核定义点、原生对象、可见数值、圆心、端点和半径。它无法证明任意机械尺寸的设计语义或制造合规。
- `scripts/retrofit.py` 只为已识别的 C06 版式提供受控的改图实例。用 AutoCAD 读取 DWG 副本，在临时 DXF 里按图号、文字、位置与尺寸定义识别字段，以真实 DIMTOL、DIMTP、DIMTM 添加对称公差。再另存 CAD 文件并复查。仅适用于此训练模板。其他 DWG 必须先做字段与标注映射，确认授权后扩展。
- `scripts/laser.py nest` 使用不旋转的排架算法。输入矩形净尺寸、板材、数量、孔位、净边距和最小孔间壁厚。输出名义 CUT.dxf、含板边与编号的预览、坐标清单和成本估算。材料费按整板毛重，另加名义切长和准备费。参数确认前不能用来报价。刀缝、微连、引入线、尖角处理与机床后处理留给 CAM。
- `scripts/laser.py unfold` 对内 R、板厚 t、K 因子、外宽 W、两侧相等外腿 H、轴向长度 L 建模。两道 90° 弯的单折 BA = π(R+Kt)/2，BD = 2(R+t)−BA，总展开宽 W+2H−2BD。折弯层单独保存。需用实测折弯表校准。
- `scripts/fit.py 32 H7/g6` 只查收录的 (30,50] mm 孔轴组合。样本 Ø32 的直径间隙范围 0.009 至 0.050 mm，表中偏差单位 μm。超范围、无来源、上偏差小于下偏差均阻断。请核对 [GB/T 1800.2-2020 状态](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=8450464EA932756AE6C10593E68AA1AF)、[SKF 表 3](https://cdn.skfmediahub.skf.com/api/public/0901d19680154a05/pdf_preview_medium/0901d19680154a05_pdf_preview_medium.pdf#page=76)与项目批准偏差表。
- `scripts/cad_bom.py` 除图号、名称和数量外还核对有值的单位、规格、版次、材料和来源。缺失字段在 pending 中列明。`--excel` 由 `bom_excel.py` 和 `bom_export.mjs` 生成 XLSX，并重新导入检查数量、行号与计算值。

## SOLIDWORKS 和非标模板

`scripts/industrial.py` 以 STEP 单体和静态装配表达包络、孔、焊接方管、槽型型材、U 罩和运动位置。配套出图与推料机的钣金展开依赖同级的 autocad-skill 文件夹。项目建模从 `assets/automation.json` 或 `assets/automation-library.json` 读取，与 `sizing.json` 放在同一目录。用 `--template frame/profile/pusher/fixture/servo/conveyor` 对应的快捷任务选择，直接使用 industrial.py 时 pusher 走单独的 automation.json，不传 --template。

| 任务 | 默认规模 | 验证边界 |
|---|---|---|
| frame | 方管 30×30×2，4 纵梁、4 横梁、4 立柱 | 净长清单及装配边界，焊脚、变形、残余应力及实际接头需复审 |
| profile | 12 个四槽铝型材构件 | 教学简化截面，供应商型材、角件、紧固件和真实截面惯性矩须另核 |
| pusher | 600×400×562，10 种 21 实例 | 行程 160、取 5 个位置。按零件图和气缸包络检查空间，安全防护、接头、螺钉及限位待核 |
| fixture | 3 支承、2 侧挡、1 端挡，8 种 14 实例 | 等效压头位置为直线运动，实际夹臂转动及焊接热影响另审 |
| servo | 6 种、7 实例，行程 200 | 轴向几何包络，联轴器和螺母细节按实际型号重建 |
| conveyor | 3 种、5 实例 | 展示上行段及双辊，回程输送带、轴承座、驱动与张紧需完善 |

`shop_draw.py` 提供 A2 正投影、轴测、零件说明、总装明细、焊接接头示意、折弯说明。每个非标任务的 `report.json`、`sheet-proof.json`、`BOM` 和项目核对单是联查入口。`--drawings dxf` 只做可编辑 DXF，`--drawings cad` 额外生成 DWG 与 PDF 并回读，`--excel` 额外导出 XLSX。在工业项目中只对脚本明确表达的几何核验，未完成工艺和安全评审时保持 HOLD。

`sw.py export 受控副本.SLDPRT --flat -o 新目录` 需要本机 SOLIDWORKS。`Native.cs` 检查单个钣金体，使用 ExportToDWG2 的掩码 1 获取展开几何，掩码 5 另存带折弯线的参考图。`flat_check.py` 核对 mm 单位、两图外形、重复边和成对端点。复杂多体、样条、未知单位及轮廓仍需专用验证。

## 计算和项目跟踪

`sizing.py 输入.json 新目录` 从给定输入计算气缸、夹具、驱动电机、伺服、轴承、导轨、滚珠丝杆和开式同步带的初选指标。样例系数和候选表不代表具体厂商。给定 18 kN 额定动载荷的轴承寿命约 8746 h，低于 12000 h，退出码 2。21 kN 示例约 13889 h。实际按载荷谱、静强度、可靠性、速度、润滑和厂家曲线复核。计算书列出公式、数据及来源。

定位基准、工艺和受控件号应写进任务，热处理与表面处理只在有依据时指定。静态干涉、离散行程与连续运动、受力仿真各自留存证据。仿真按真实工况建立研究，核对约束、材料、网格收敛和反力平衡后再给结论。无许可时只交准备清单。UG/NX、Creo、CATIA 使用 STEP 交换，目标宿主还需重测。
