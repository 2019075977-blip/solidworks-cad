---
name: solidworks-cad
description: 用 SOLIDWORKS 进行机械三维建模、定位装配、工程图和批量格式转换，处理 SLDPRT、SLDASM、SLDDRW、STEP、STL、DWG、DXF、PDF。支持法兰、阶梯轴套、带孔板、孔阵列及静态装配的参数化任务、装配干涉和尺寸校核。用户提到 SolidWorks、SW 建模、三维零件出图、装配体或原生文件转换时使用。没有安装 SOLIDWORKS 时仍可生成交换模型、预览和配套二维图。
---

# SOLIDWORKS 机械建模与出图

根据自然语言、草图、尺寸表或源文件直接完成工作。由你编写任务并执行，不要让用户手工填 JSON。交付时分开列出原生文件、交换模型、工程图和未完成项。

## 选择路径

- **新零件与装配**　先看项目模型、单位、基准、视图、图框、图号和已给定的装配要求。读 [任务参数](references/geometry.md)，选 [法兰组件](assets/flange-set.json) 或 [安装板](assets/plate.json) 为起点，在项目中新建 UTF-8 任务。按几何需要组合回转段、孔和板件，删去不属于该项目的示例参数、说明和标准。需要其他特征时依据项目要求扩展建模逻辑，并同步更新二维表达和校核。严禁把缺特征的代理形体当作完整成品。
- **已有 SOLIDWORKS 文件**　读 [原生接口和批量导出](references/native.md)。先确认目标配置、图纸和全部引用，优先导出现有工程图。现有零件或装配没有工程图时，按需用 `export --make-drawing` 新建关联三视图草稿。不得用保存副本冒充完整 Pack and Go。
- **已有 STEP/STP**　先用 `inspect` 检查单根模型，再用 `from-step` 输出 STL、预览和投影参考图。投影方向取自原始坐标。通用视图只标外形范围，不推断内部特征或制造条件。
- **没有 SOLIDWORKS**　用 Open CASCADE 生成真正的 STEP 实体、STL、明细和离线三维预览。可用 `autocad-plot` 时再生成配套 DWG、DXF、PDF。保留 `job.json` 作为以后重建原生文件的参数源。不能将扩展名改为 SLDPRT、SLDASM、SLDDRW，也不能凭 STEP 推断已有模型的特征树、配合或签审内容。
- **制图和校核**　读 [制图与验收](references/review.md)。未指定时，新图采用机械制图习惯，先按毫米、第一角法、A3 横向拟稿。原生工程图使用本机或用户指定的样板。对图形与功能有实质影响的缺项先从已有资料核对，再询问必要参数。材料、公差、表面质量、热处理和签名均以实际依据为准。

## 执行命令

在项目根目录执行。`$skill` 为本技能实际位置，路径示例为用户级安装。无界面参数校核使用 Python 3.10+ 标准库。新建结果目录，遇同名目录自动追加序号。源文件不覆盖。

```powershell
$skill = Join-Path $HOME '.codex\skills\solidworks-cad'
$sw = Join-Path $skill 'scripts\sw.py'
$env:PYTHONUTF8 = '1'
python $sw doctor
python $sw check '.\任务.json'
python $sw build '.\任务.json' -o '.\成品'
python $sw inspect '.\成品\三维模型\FL-100.step'
python $sw from-step '.\零件.step' --id R-01 --title '外形参考图' --drawings required -o '.\投影'
python $sw export '.\原始图纸' -o '.\批量输出'
python (Join-Path $skill 'scripts\book.py') '.\成品' -o '.\工程图册.pdf'
```

1. 按 `doctor` 实测结果选择环境。`ocp` 缺失且需要交换模型时，先查 `SW_CAD_PYTHON` 和项目的 `.solidworks-runtime`。若确实缺失，在用户允许安装项目依赖的环境运行 `python $sw setup`。它在当前目录新建独立环境并安装锁定版本的 Open CASCADE Python 包，无需改变全局 Python。已有可用环境不重复安装。详见 [运行环境](references/native.md)。
2. `check` 离线验证几何参数、孔边距、引用、指定的同轴与直径间隙，不能取代实体干涉计算。`build` 默认 `--mode auto`，有条件时同时跑原生和交换流程。`--mode neutral` 仅跑交换流程，`--drawings required` 要求配套二维图生成，`--drawings off` 仅跳过 AutoCAD 路径。明确要求两条流程都成功时用 `--mode both`。安装 SOLIDWORKS 后用 `build <job.json> --mode native` 生成原生及其导出文件，加 `--only-native` 可只生成原生格式。
3. 无法连接 SOLIDWORKS 时不以编译通过代替实机运行。AutoCAD 遇 `Problem with setting up current profile` 时，在允许加载当前用户配置的本机环境重试。不要放宽 CAD 安全策略。若部分失败，检查 `report.json`、`native-report.json`、`AutoCAD.log` 及各图纸日志，保留成功项并处理失败原因。

## 交付

需要合并配套工程图时，运行 `scripts/book.py`。它接收一个或多个输出目录，按图号及图名写入书签，并核对各页纸张和书签指向。使用安装了 pypdf 的 Python 或 Codex 自带环境。

检查 STEP 回读组件数和位置、单位、体积、STL 闭合、零件数量、实体干涉以及 PDF 图幅、线型、文字、尺寸和图号。打开渲染结果复核实际版式与关键视图。原生工程图是关联三视图草稿，配套图为独立二维表达。不要宣称两者自动双向同步。明确用户可打开的路径，说明假设、已核范围、待确认事项及必要运行条件。
