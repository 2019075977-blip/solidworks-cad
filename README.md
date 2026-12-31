# SOLIDWORKS 机械建模与出图

[中文](README.md) · [English](README.en.md) · [v2.1.1](CHANGELOG.md) · [ZIP](https://github.com/2019075977-blip/solidworks-cad/releases/download/v2.1.1/solidworks-skill.zip) · [完整双技能包 / Both skills](https://github.com/2019075977-blip/solidworks-cad/releases/download/v2.1.1/CAD-SW-Skills-v2.1.1.zip)

**v2.1.1 实测 90/100**，上版 86 分。GPT‑6‑Luna 按原表独立复测，7 条否决项均未触发。[逐项复核](docs/review.zh.md) · [独立实测](docs/evidence/luna-final-211.md) · [Excel 复评分表](docs/scorecard.xlsx)

[六版编译](references/interop-check.md) · [实测配合与质量](references/fits.md) · [新题 STEP](examples/LP-21-01.step) · [Excel](examples/LP-21-BOM.xlsx)

推料机包含 10 种、21 个模型实例，默认行程为 160 mm。装配中的气缸、导轨等按简化包络建模。工程示例和 BOM 状态均为待核。 STEP、IGES、STL 和 AutoCAD 配套图已实测。SOLIDWORKS 2019 与 2022 至 2026 的接口库编译通过，原生主程序、原生 BOM、钣金与 Simulation 待实机验证。

![气缸推料装配与拆分 / Pusher assembly and exploded view](docs/pusher.png)

## 可以做什么

| 任务 | 调用入口 | 回读 |
|---|---|---|
| 参数系列、法兰、板件、轴套 | `quick.py`、`series.py`、`sw.py` | STEP 实体、IGES、STL、几何体积、孔轴、装配实例 |
| 方管机架、铝型材、推料、输送、伺服、焊装夹具 | `industrial.py`、`shop_draw.py` | 实际实例、工程图、行程抽样、型材及焊缝表 |
| 选型计算书 | `sizing.py` | 气缸、夹紧、电机、伺服、轴承、导轨、丝杆及同步带 |
| 版本与材料清单 | `bom.py`、`--excel` | STEP 实例、CAD 明细、规格、数量、质量和变更 |
| 双软件工程图 | `sw.py build / from-step` | 配套 CAD 的图号、标注、DWG 重开、PDF 页面 |
| 原生桌面接口 | `sw.py export --flat`、`Native.cs` | 待实机核对原生重建、BOM、折弯线和轮廓 |

[推料机 STEP](examples/P-100.step) · [13 张工程图](examples/P-100.pdf) · [Excel BOM](examples/P-100-BOM.xlsx) · [选型计算书](examples/sizing.md) · [法兰组件](examples/FL-100.step)

## 安装和首次出图

下载上面的 ZIP，在本地解压后将含 SKILL.md 的文件夹放入用户技能目录，名称为 `solidworks-skill`。需要联合出图时，解压完整包并使用其中的启动中心。命令行安装可在新的目录执行下列 PowerShell 命令。使用已有客户端的 `.codex\skills` 目录时替换路径，避免同名重复安装。

```powershell
$folder = Join-Path $HOME '.agents\skills\solidworks-skill'
git clone https://github.com/2019075977-blip/solidworks-cad.git $folder
Set-Location $folder
python -m venv .venv
$py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $py -m pip install --only-binary=:all: -r requirements.txt
& $py -B scripts/sw.py doctor
```

如果使用 ZIP，进入解压后的技能根目录，从 `python -m venv .venv` 一行开始。后续命令使用同一个 PowerShell 窗口。重新打开窗口时用上面的 Resolve-Path 行恢复 `$py`。使用联合包时改用“检查环境”显示的解释器。

新开 Agent 会话，发一句话即可开始。

> 用 $solidworks-skill 用默认教学样例做气缸推料机。交付装配 STEP、各张 DXF、罩壳展开、Excel BOM、选型计算书和五个位置的静态干涉结果。

也可在安装目录直接运行。

```powershell
& $py -B scripts/quick.py flange-B out/flange --excel
```

建议 Python 3.12 x64。使用工业模板请与 autocad-skill 同级安装。独立配套 DWG/PDF 需要 AutoCAD。无 SOLIDWORKS 时选 neutral，原生文档需要相应许可。 Excel 自动导出需要 Codex 随附的 Node 和电子表格组件。缺失时保留 CSV 和 JSON 并提示依赖。

## 工程复核

本次两技能联合验收 14 题，13 项通过，1 项因缺少 SOLIDWORKS 主程序跳过。5 道岗位题中，4 项完成规定评审范围，原生双软件链仍需实机验证。样例按中国机械制图习惯使用毫米与第一角法。客户模板、材料、公差、工艺、安全、签审及商业软件授权按项目确认。所有示例均供设计复核。

Agent 生成的扩展代码先建立备份和工作副本，由本人审阅批准后执行。失败时先核对当前结果，禁止盲重放。

[中文教程](docs/tutorial.md) · [English tutorial](docs/tutorial.en.md) · [固定命令](references/quickstart.md) · [功能矩阵](references/functions.md) · [工程任务](references/engineering.md) · [BOM](references/bom.md) · [版本](references/versions.md) · [配套技能](https://github.com/2019075977-blip/autocad-plot)

## 如何复核这一版

新增 [C06 教学图框核验](docs/evidence/c06-accepted.json) 和 [两轮人工决定记录](docs/evidence/operator-trial.json)。教学样图仍待工程签审。审批只对本次样例有效。

两套技能的 62 项单元测试均通过。48 份样图共核对 166 个直接尺寸。六类非标模板共出 43 张配套图，另有两份展开文件。[逐项复测记录](docs/final-review.json)

[100 分复查表](docs/rubric.zh.md) · [14 道带数字判据的题](docs/acceptance.zh.md) · [联合验证记录](docs/verification.json) · [English rubric and tests](docs/validation.en.md)

公开联合包保留脚本、示例 DXF、STEP、STL、PDF、Excel 和校核记录。为保护工作站信息，公开 DXF 已清除最后保存者，原始 DWG 和 IGES 样本仅保留在本地。公开包中用 `& $py -B tests/industry.py --exchange-only` 复测，缺 DWG 的项目会标为部分验证。在授权主机上运行 `& $py -B tests/run_acceptance.py fresh-test --autocad` 可重新生成工作文件并回读。
