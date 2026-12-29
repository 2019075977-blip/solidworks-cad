# SOLIDWORKS 机械建模与工程图

从一份尺寸表生成三维零件和静态装配，检查孔位、间隙与实体干涉，导出 **STEP、STL、零件明细和离线预览**。配合 AutoCAD 可以出 DWG、DXF、PDF。安装 SOLIDWORKS 后还可以尝试原生建模和已有文件批量导出。

[安装与首次运行](#快速开始) · [实操教程](docs/tutorial.md) · [建模参数](references/geometry.md) · [原生接口](references/native.md) · [下载 ZIP](https://github.com/2019075977-blip/solidworks-cad/archive/refs/heads/main.zip)

![法兰定位组件的装配状态与轴向分解，含上下法兰、隔环、带肩导套和六根定位销](docs/assembly.png)

**先看成品**　[总装 STEP](examples/FL-100.step) · [总装 STL](examples/FL-100.stl) · [单件 STEP](examples/FL-101.step) · [七页 A3 工程图册](examples/mechanical-drawings.pdf) · [复现参数](assets/flange-set.json)

示例包含 5 种零件、10 个组件实例。回读 STEP 得到 10 个实体，装配外形为 160 × 160 × 44 mm。45 对组件经包围盒筛选后，对其中 19 对做了实体求交，未发现超过计算阈值的体积重叠。

## 你的电脑能做什么

| 环境 | 可用功能 | 验证情况 |
|---|---|---|
| Python 3.10+ | 校验尺寸、单位、孔距、壁厚、装配引用和指定的配合间隙 | 已实测 |
| Python + Open CASCADE | 创建参数化零件、装配和分解预览，输出 STEP、STL、CSV，回读实体与网格 | 已实测，Windows x64 / Python 3.12 |
| 上述环境 + [autocad-plot](https://github.com/2019075977-blip/autocad-plot) + AutoCAD | 零件图、装配图、剖视、轴测、明细表，导出 DWG / DXF / PDF，也能从已有 STEP 生成参考图 | 已在简体中文 AutoCAD 2019 实测 |
| Windows + SOLIDWORKS 桌面版 | 原生 SLDPRT、SLDASM、SLDDRW，已有文件和配置批量导出 | 2019、2024 接口库编译及离线参数验证通过。尚未在 SOLIDWORKS 主程序中运行验证 |

> **没有安装 SOLIDWORKS 也能做三维模型。** 使用 `--mode neutral --drawings off` 即可。STEP 可交换实体和装配层次，STL 是三角网格。两者都不包含 SOLIDWORKS 原生特征树。仓库不附带商业软件、许可证、样板或接口 DLL。

## 快速开始

### 1. 安装技能

在 PowerShell 执行以下命令。若已下载 ZIP，把解压后的仓库目录改名为 `solidworks-cad`，放在同一位置即可。

```powershell
$skills = Join-Path $HOME '.agents\skills'
New-Item -ItemType Directory -Force -Path $skills | Out-Null
$root = Join-Path $skills 'solidworks-cad'
git clone https://github.com/2019075977-blip/solidworks-cad.git $root
```

确认 `$root\SKILL.md` 存在。若客户端使用 `$HOME\.codex\skills`，将 `$skills` 改为对应目录，只选一处安装。打开新会话，输入 `$solidworks-cad` 调用。也可不使用 Codex，直接运行下面的脚本。

### 2. 生成第一个三维装配

在同一个 PowerShell 窗口中，进入自己的工作目录。`setup` 只需在尚未配置 Open CASCADE 时运行一次。它会在当前目录创建 `.solidworks-runtime` 并下载锁定版本的 Python 依赖。

```powershell
$env:PYTHONUTF8 = '1'
$sw = Join-Path $root 'scripts\sw.py'
$job = Join-Path $root 'assets\flange-set.json'
python $sw doctor
python $sw check $job
python $sw setup
python $sw build $job --mode neutral --drawings off -o '.\法兰组件'
python $sw inspect '.\法兰组件\三维模型\FL-100.step'
```

打开 `法兰组件\三维预览.html`，拖动旋转，滚轮缩放，移动“分解”滑块或单独选择明细中的零件。预览内嵌实际导出的网格，无需外部服务。可选 Node.js 22.2+ 用于额外生成静态 PNG。

| 生成的文件 | 用途 |
|---|---|
| `三维模型\FL-100.step` | 可导入 CAD 的总装实体，保留组件层次 |
| `三维模型\FL-101.step` 至 `FL-105.step` | 单独打开或复用每种零件 |
| `三维模型\*.stl` | 网格查看，按毫米解释。打印前先确认单件、方向和公差 |
| `零件明细.csv`、`校核记录.md` | 查看零件数量、体积、孔位和干涉检查 |
| `job.json` | 修改参数、复跑，或转到有 SOLIDWORKS 的电脑生成原生文件 |

### 3. 直接在对话里使用

> 使用 $solidworks-cad 做一个外径 120、中心通孔 Ø52、厚 18 的法兰。8 个 Ø9 孔均布在 Ø94 的分度圆上。再同轴装入内孔 Ø30、外径 51.8、长 18 的导套，正面加 Ø68、厚 5 的凸肩。单位 mm。检查装配干涉，给我 STEP、STL、明细和预览。

> 使用 $solidworks-cad 读取我的 STEP，生成第一角法三视图和轴测图。调用 $autocad-plot 输出 DWG、DXF 和 A3 PDF，列出无法从模型判断的制造尺寸。

## 工程图示例

![法兰定位组件总图，含主视、A-A 剖视、序号、轴测与明细栏](docs/drawing.png)

[七页图册](examples/mechanical-drawings.pdf)按总装、基座法兰、上法兰、隔环、带肩导套、定位销和独立安装板排序。图册使用演示图框和示例尺寸，材料、制造公差与签审需按实际项目补齐。

## 使用边界

- 内置几何包括等厚法兰、板件、阶梯轴及轴套、圆孔和分度阵列。装配支持 XYZ 平移与绕 Z 轴旋转。静态固定实例不能替代运动配合。
- `from-step` 适合从已有 STEP 做外形参考图。程序不会从中恢复原始特征、材料、装配意图或完整的加工尺寸。
- 原生三视图草稿与独立 AutoCAD 配套图有不同的生成路径。配套图的剖面和明细不会自动写回 SLDDRW。
- 核对[制图与验收清单](references/review.md)，再决定是否适合正式发放。示例及测试结果不构成制造批准。
