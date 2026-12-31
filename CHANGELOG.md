# 更新日志 / Changelog

## v2.1.1

### 中文

- 原表独立复核从 86 分提高到 90 分，7 条否决项均未触发。AutoCAD 2019 联合实测 13 项通过，S07 因缺 SOLIDWORKS 主程序跳过。
- C06-160 教学项目 A2 横向图框获得项目委托人认可。校核了 18 条线、12 个字段及配置摘要。范围限该图号和 1:1 模板。
- 审批练习的第一份计划由本人拒绝，输出为空。第二份计划单独批准，重开 DXF 后核实有一个 R20 圆。两份一次性计划均拦截重放。
- 仍需 SOLIDWORKS 原生文档、配合和 BOM 的工作站验证，以及 AutoCAD 2025 实测。样件维持待审状态，后续扩展代码需分别审批。

### English

- The independent result rose from 86 to 90 on the original rubric. All seven veto checks were clear. The AutoCAD 2019 run passed 13 cases. S07 requires a licensed SOLIDWORKS host.
- The project owner accepted the A2 landscape title frame for the C06-160 teaching exercise at 1:1. We checked 18 segments, 12 cells and the profile digest.
- The operator rejected the first exercise and approved a second request. The first produced no files. The second yielded one verified R20 circle. Both consumed plans rejected replay.
- SOLIDWORKS native documents, solved mates, drawing BOM and AutoCAD 2025 host operation remain pending. Engineering release is on hold. Each new extension requires its own decision.

[中文教程](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.1/docs/tutorial.md) · [English guide](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.1/docs/tutorial.en.md) · [Luna 独立复核](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.1/docs/evidence/luna-final-211.md) · [Review](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.1/docs/validation.en.md)

## v2.1.0　2026-12-30

### 中文

- 2019 与 2022 至 2026 六个年版的 12 份 SOLIDWORKS 接口程序集通过签名检查。两个 C# 源文件各编译六次，12 次离线参数验证通过。
- A、B 版法兰各实测 20 组静态配合关系。增加原生清单与设计 BOM 的文件名、配置和数量对账。新增 LP-21 安装板 STEP、Excel 与输入参数。
- 新增名义钢材密度来源和 5 组 STEP 体积与 BOM 质量复算。真实材料证明、原生三类文件、运动配合与原生明细表仍需工作站实测。
- 原表独立实测从 80 分提高至 86 分。62 项单元测试全部通过，联合验收 13 项通过、1 项待 SOLIDWORKS 实机。当前保留 9 分原生 SW、2 分项目批准模板、2 分真人审批操作及 1 分 AutoCAD 2025 实机的缺口。
- 独立安装请选择对应的 skill.zip。联合包包含两套源码、复评表、验收脚本和脱敏样图。公开样本省略带工作站信息的 DWG、IGES。旧目录存在时先备份并核对个人修改。

### English

- Verified all twelve signed SOLIDWORKS interop assemblies for 2019 and 2022–2026. Compiled two C# sources per year and validated twelve offline plans.
- Measured 20 static fit relationships per flange variant. Added top-level BOM reconciliation for file names, configurations and counts, plus the LP-21 STEP and Excel sample.
- Added a traceable nominal steel density and reconciled five sets of STEP volumes against their BOM masses. Material certification, native documents, solved mates and the drawing BOM remain pending.
- GPT-6-Luna independently awarded 86/100, up from 80. All 62 unit tests passed. The joint run passed 13 checks and skipped one native SOLIDWORKS test. Outstanding evidence covers native SOLIDWORKS operation (9 points), project template approval (2), human approval and rejection (2), and AutoCAD 2025 host operation (1).
- Use the individual skill ZIP for one installation. The joint ZIP includes both source trees, the scorecard, tests and sanitized samples. Original DWG and IGES containing workstation metadata stay local. Back up custom changes before updating.

[中文教程](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.0/docs/tutorial.md) · [English tutorial](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.0/docs/tutorial.en.md) · [逐项复查](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.0/docs/review.zh.md) · [Independent results](https://github.com/2019075977-blip/solidworks-cad/blob/v2.1.0/docs/validation.en.md)

## v2.0.0　2026-12-30

### 中文

- 36 项单元测试通过。联合实测 13 项通过，1 项等待 SOLIDWORKS 桌面许可环境。六种非标模板离线生成 43 张配套图。
- 对原生工程图导出增加配套 AutoCAD 严格盘点，核查模型空间及各布局的直接尺寸。补充 6 种模板实测和选型、BOM 教程。
- 新增六类非标设备模型，含机架、槽型框架、推料、输送、伺服和焊装夹具。新增八类选型初筛、工艺字段和 BOM 对账。
- STEP 回读实际装配实例和孔轴，增加 IGES、按给定密度计算的质量、系列配置差异、Excel BOM、离线分解和独立配套工程图。
- 新增单体钣金 ExportToDWG2 及原生顶层 BOM 模板分支。修正了圆弧和椭圆投影、明细栏碰撞、孔径符号和未核材料标准的状态。
- 目录安装名为 `solidworks-skill`，原仓库地址继续有效。旧版工作目录保留时请用显式技能名，避免路由歧义。
- 增加 L1 固定流程、L2 调用模板、L3 真人批准执行器，以及 46 项本产品业务矩阵。联合包提供 100 分复查表、14 道基础题、5 道岗位题及逐文件源码。
- GPT-6-luna 独立试用单项自评为四孔铝板 96、六销装配 99、气缸推料 84。整包独立评分 80/100，限已验证范围。STEP、IGES、STL 和 AutoCAD 配套图已实测。SOLIDWORKS 2019、2022、2023、2024 的接口库编译通过，原生主程序、原生 BOM、钣金与 Simulation 待实机验证。
- 公开包去除了 DXF 工作站身份信息，DWG 与 IGES 样本留在本地。公开包在解压目录将 `$py` 设为检查环境显示的 Python 路径，运行 `& $py -B tests/industry.py --exchange-only` 明确标记部分复查。

### English

- All 36 unit tests passed. The joint run passed 13 checks and skipped the licensed SOLIDWORKS desktop test. Six equipment templates produced 43 drawing sheets offline.
- Native drawing exports request strict inspection of direct dimensions in model and paper space from the paired AutoCAD skill. The guide covers the six equipment templates, sizing and BOM readback.
- Added six equipment presets, eight sizing calculations, process metadata and occurrence-level BOM checks.
- Added STEP occurrence and hole-axis verification, IGES, density-based mass, variant comparison, Excel export, offline previews and companion engineering drawings.
- Added single-body flat pattern and native top-level BOM paths. Corrected conic projections, table spacing, diameter labels and material review flags.
- Install this version under `solidworks-skill`. The GitHub repository URL is unchanged. Invoke the new name explicitly if an earlier version is installed.
- Added fixed workflows, adaptation templates, a human-approved execution path and 46 domain entries for this product. The joint toolkit includes a 100-point rubric, 14 baseline tests, 5 industrial scenarios and a source compendium.
- GPT-6-luna task self-ratings were 96 for the four-hole plate, 99 for the six-pin flange and 84 for the pusher. The separate full-package assessment was 80/100, limited to verified workflows. The CAD and neutral-model routes were executed. Native runners compiled against 2019 and 2022–2024 SOLIDWORKS interfaces. Desktop rebuilds, native BOM insertion, sheet metal export and Simulation need a licensed workstation.
- The public edition removes workstation metadata from DXF and omits original DWG and IGES samples. Set `$py` to the Python path shown by doctor. Use `& $py -B tests/industry.py --exchange-only` in the extracted joint archive for a partial replay.

[中文首页](https://github.com/2019075977-blip/solidworks-cad/blob/v2.0.0/README.md) · [English overview](https://github.com/2019075977-blip/solidworks-cad/blob/v2.0.0/README.en.md) · [完整版本 / Release](https://github.com/2019075977-blip/solidworks-cad/releases/tag/v2.0.0)
