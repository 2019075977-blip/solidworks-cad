---
name: solidworks-skill
description: SOLIDWORKS 零件、装配、非标推料机、焊装夹具、伺服、选型计算书、干涉、Excel BOM 与 AutoCAD 联动出图。Use for SolidWorks modeling, assemblies, mechanical sizing and STEP/IGES/STL or SLDPRT/SLDASM/SLDDRW workflows.
metadata:
  version: "2.1.0"
---

# SOLIDWORKS 建模、装配与工程图

[English workflow guide](references/guide.en.md) · [English matrix](references/functions.en.md)

## 2.1 项目复核

先按 [接口验证](references/interop-check.md) 将实际注册版本与目标程序集核对。对带配合规则的中性装配，检查 [STEP 圆柱面和数量](references/fits.md)。S01、S02、S06 与 LP-21 的理论质量用 mass_basis.py 独立核对密度依据、单位和零件 STEP。实际项目另核供方材质与密度。在 report.json 中读取 fit_readback、native_bom_readback，分别报告实测静态配合与原生表核验情况。原生导出还要看配套 CAD 的 association_checks。存在歧义时列明需人工复核的尺寸。

## 入口选择

先看 [快速卡](references/quickstart.md)和 [工程交付说明](references/engineering.md)。按目标匹配 `scripts/quick.py` 的预置任务。系列法兰 A/B、八孔套件、推料机、框架、输送段、夹具、伺服及选型书只需选择参数或模板。只在用户允许演示参数时直接选用样例。若给定新尺寸，复制相应 JSON 后用 `sw.py build` 或 `industrial.py`。优先检查结果目录内的 `report.json`、BOM 和实际文件；遇到异常先核实原因。

由 Agent 安排工作、运行程序并提交证据。先读 [安全规则](references/safety.md) 和 [功能矩阵](references/functions.md)。按 [API 路由](references/api-routing.md) 选择当前可用的一层，避免把能调用的接口写成已完成的工程。

1. 对照源数据确认基准、单位、关键尺寸、质量依据、配合、活动配置、投影、图框、授权与交付格式。无明确约定时按毫米、第一角法、A3 拟稿。无密度时只交体积与几何形心。不得推测公差或获批材料。
2. **固定任务**。按 [几何格式](references/geometry.md) 建立参数源。板件、通孔、平法兰、回转段、静态装配及 [系列件](assets/family.json) 先离线检查。交换路线输出精确实体及网格。目标是原生文件时读 [原生说明](references/native.md)，先验证 COM、模板和接口库。`autocad-skill` 输出独立的二维配套图，不能代替原生关联工程图。
3. **非标准特征和插件**。按矩阵选择 C#、COM 或 VBA 模板，针对实际版本编写调用。现场载荷先走 `api_runner.py plan`，等待本人在窗口中批准。仿真求解、共享库写入和 PDM 锁定或状态迁移还需独立业务授权。没有许可或没有独立验证时说明阻断，保存可复现输入。
4. **独立复核**。按 [机械标准](references/gb.md)、[验收清单](references/acceptance.md) 和 [专业审查](references/review.md) 重开并比对零件、配置、位置、孔轴、体积、质量、图纸标注和 BOM。结果分成已验证、仅编译、待实机、失败。未通过不得报成品。

## 命令

物料清单按 [BOM 规则](references/bom.md) 核对。`bom.py` 在交换流程生成 BOM、实例表与待核清单，`diff` 比较版次。使用 `--bom-template` 请求原生顶层 BOM。原生表、独立 CAD 明细和采购放行分开确认。

`$s` 为技能根目录，`$py` 为项目受信任 Python。`--mode neutral` 无需安装主程序，`--mode native` 需要桌面版，`--mode both` 要求两条路径。`--drawings required` 表示还要运行配套 AutoCAD 路线。

```powershell
& $py -B "$s\scripts\sw.py" doctor
& $py -B "$s\scripts\sw.py" check "$s\assets\acceptance-set.json"
& $py -B "$s\scripts\series.py" "$s\assets\family.json" '.\系列'
& $py -B "$s\scripts\sw.py" build '.\系列\A.json' --mode neutral --drawings off -o '.\装配A'
& $py -B "$s\scripts\sw.py" inspect '.\装配A\三维模型\FL-100.step'
& $py -B "$s\scripts\sw.py" build '.\系列\B.json' --mode neutral --drawings required -o '.\装配B'
& $py -B "$s\scripts\sw.py" build '.\系列\B.json' --mode native --only-native -o '.\原生B'
& $py -B "$s\scripts\sw.py" export '.\源图' --iges -o '.\转换'
```

第一次使用先核对 [环境](references/api-routing.md)。只对已有本地副本运行。已有工程图多页 PDF 与单页 DWG/DXF 分别核对。固定装配不代表建立了运动配合。
