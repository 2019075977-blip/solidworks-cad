# 更新日志 / Changelog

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
