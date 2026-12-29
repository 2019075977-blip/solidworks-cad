# 从尺寸到装配，再到工程图

[返回首页](../README.md) · [完整输入字段](../references/geometry.md) · [原生接口与样板](../references/native.md) · [制图校核](../references/review.md)

下文假设已下载仓库，在**仓库根目录**打开 PowerShell。实际模型可保存在任意独立工作目录，命令中的输入和输出路径按项目修改。只运行来源可信的脚本和模板。

## 一、先确定自己能走哪条路径

```powershell
$env:PYTHONUTF8 = '1'
$sw = (Resolve-Path '.\scripts\sw.py').Path
python --version
python $sw doctor
python $sw check '.\assets\plate.json'
```

- `native.ready` 为 `false` 时，可以先建立 STEP / STL。该状态仅检测必要文件和注册，不验证许可是否可用。
- `ocp` 为空时，在计划生成模型的工作目录运行一次 `python $sw setup`。建议使用 x64 Python 3.12 和支持 `--python` 的 pip。已配置可用环境后再次运行 `doctor`。
- 若已有其他可信环境，可以指定 `$env:SW_CAD_PYTHON` 为对应解释器的完整路径。不要把未知项目附带的可执行文件当作 Python 运行。
- `drawing_script` 和 `drawing_dependencies` 用来排查配套二维图环境。仅需要 STEP、STL、明细及预览时，可明确指定 `--drawings off`。

## 二、修改四孔安装板

基于[四孔板](../assets/plate.json)把板长改为 200，宽 120，厚 12，四个 Ø12 孔到相邻两边各 20 mm。模型原点在底面中心，X 方向的孔中心坐标为 ±80，Y 方向为 ±40。

```json
{
  "project": "DEMO-20",
  "title": "安装板演示",
  "units": "mm",
  "demo": true,
  "parts": [
    {
      "id": "BP-20",
      "name": "四孔安装板",
      "type": "plate",
      "size": [200, 120, 12],
      "holes": [[-80,-40,12], [80,-40,12], [-80,40,12], [80,40,12]],
      "min_wall": 10,
      "scale": "1:1"
    }
  ]
}
```

将上面的 JSON 保存为 UTF-8 的 `plate-20.json`，执行以下命令。

```powershell
python $sw check '.\plate-20.json'
python $sw build '.\plate-20.json' --mode neutral --drawings off -o '.\out\plate'
python $sw inspect '.\out\plate\三维模型\BP-20.step'
```

`inspect` 应读回 1 个实体，外形 200 × 120 × 12 mm。孔边到板边的最小净距为 20 − 6 = 14 mm。把 `min_wall` 改成 15 再运行 `check`，应在建模前提示净距不足。这里的 10 和 15 是演示阈值，生产要求由项目确定。

## 三、装配一套法兰

[法兰组件任务](../assets/flange-set.json)中的零件均沿 +Z 建立。各组件安装位置见下表。六根销随基座法兰孔阵列放置，调整孔数量时须同步核对另一块法兰、定位销和引出线。

| 图号 | 名称 | 装配数量 | 轴向范围 mm |
|---|---|---:|---|
| FL-101 | 基座法兰 | 1 | 0 至 20 |
| FL-103 | 隔环 | 1 | 20 至 24 |
| FL-102 | 上法兰 | 1 | 24 至 36 |
| FL-104 | 带肩导套 | 1 | 0 至 42 |
| FL-105 | 圆柱定位销 | 6 | −2 至 38 |

```powershell
python $sw build '.\assets\flange-set.json' --mode neutral --drawings off -o '.\out\flange'
python $sw inspect '.\out\flange\三维模型\FL-100.step'
```

核对总长应为 42 − (−2) = 44 mm。销孔 Ø14 与销 Ø13.8 的直径间隙是 0.2 mm，单边间隙为 0.1 mm。`explode` 只影响预览，装配校核始终使用实际坐标。检查结果分为两层。

1. `check` 按任务指定的规则计算同轴度、壁厚、配合直径差和轴向覆盖。
2. `build --mode neutral` 在三维几何中筛选可能相交的组件对，再计算交叠体积，并对写出的 STEP/STL 做回读检查。仅检查静态几何，不涉及受力、运动、变形或完整公差分析。

## 四、使用 AutoCAD 配套出图

将 [autocad-plot](https://github.com/2019075977-blip/autocad-plot) 放在与本仓库同级的目录，或显式设置变量。下例假设两份仓库并列。

```powershell
$env:AUTOCAD_PLOT_SCRIPT = (Resolve-Path '..\autocad-plot\scripts\cad.py').Path
python $sw doctor
python $sw build '.\assets\flange-set.json' --mode neutral --drawings required -o '.\out\法兰出图'
python $sw build '.\assets\plate.json' --mode neutral --drawings required -o '.\out\安装板出图'
```

在 `二维工程图` 目录按图号找 DWG、DXF 和 PDF。`drawing-jobs.json` 保存 CAD 制图任务，`report.json` 记录三维尺寸与二维标注。模型变更时从 `job.json` 重新生成整套图，避免只改二维尺寸文字。

### 把多个项目合并成带书签的图册

使用安装了 `pypdf` 的 Python。脚本也会尝试查找 Codex 随附的 Python。按参数顺序传入已完成的项目文件夹，图册书签自动使用图号和图名。

```powershell
python '.\scripts\book.py' '.\out\法兰出图' '.\out\安装板出图' -o '.\out\机械工程图册.pdf'
```

成功时输出七张 A3 图。可与[预生成的图册](../examples/mechanical-drawings.pdf)对照。已有输出不会被覆盖，重复运行时请指定新文件名。

## 五、只有 STEP 怎么办

先读取仓库中的[单件样例](../examples/FL-101.step)。也可以换成自己的 STEP 或 STP 文件。

```powershell
python $sw inspect '.\examples\FL-101.step'
python $sw from-step '.\examples\FL-101.step' --id R-101 --title '法兰投影参考图' --drawings required -o '.\out\STEP投影'
```

![既有 STEP 的投影参考图，含主视、侧视、俯视和轴测](projection.png)

没有 AutoCAD 时将 `--drawings required` 改为 `--drawings off`，仍会导出三角网格、预览和几何校核结果。输入应有单一顶层定义且包含有效实体。多个不相关的顶层定义请先在 CAD 软件里按需要组织为装配。导入时按原有世界坐标投影。如果模型姿态不适合，先校正视向。通用投影只标外形尺寸，完整圆尽量保留为圆，其他曲线可能折线化，不能直接用来生成加工刀路。

## 六、有 SOLIDWORKS 时重建原生文件

准备 Windows 桌面版 SOLIDWORKS 和可用许可，确认空白公制零件、装配样板及单页工程图样板能正常新建文件。若示例是在另一台电脑生成的，复制该项目的 `job.json` 与技能源码即可复建。

```powershell
python $sw doctor
python $sw check-api '.\assets\flange-set.json'
python $sw build '.\assets\flange-set.json' --mode native --only-native -o '.\out\原生'
python $sw export '.\原始工程图' -o '.\out\批量导出'
```

去掉 `--only-native` 后，可同时请求 STEP、STL、DWG、DXF 和 PDF。对已有零件或装配加 `--make-drawing` 可请求新增三视图草稿。`check-api` 成功表示程序能编译且参数通过验证。首次在本机运行时，先用一个样件验证重建、投影、标注和输出，再执行整批导出。具体模板选项见[原生接口说明](../references/native.md)。

## 七、排错

| 症状 | 下一步 |
|---|---|
| `No module named OCP` | 回到创建隔离环境时的目录，运行 `doctor` 核对 Python 路径，或设置 `SW_CAD_PYTHON` |
| `setup` 提示环境已存在 | 不要直接覆盖已有环境。先检查其解释器和 OCP 版本，必要时改用空白工作目录 |
| 装配检测到体积交叠 | 对照零件坐标、轴肩方向、长度增量和配合要求。只有设计允许的过盈才应另做专项分析 |
| 出图报图幅或间距不足 | 选用更小的纸面比例，检查单位与轴向尺寸，核对总装引线锚点 |
| 找不到默认工程图样板 | 用 `--drawing-template` 指向实际 DRWDOT，并确认只有一页、没有预置视图 |
| 原生重建失败 | 查看 `SOLIDWORKS/native-report.json` 及 `native.log`。遇自动约束问题可用 `--simple-sketch` 诊断，再人工补充约束 |
| 希望验证源码 | `python -m unittest discover -s tests -v` 可运行标准库测试。带 OCP 的解释器还会执行实体与 STEP 读回测试 |

首次使用请核对[验收清单](../references/review.md)及 [Codex 技能安装位置](https://developers.openai.com/codex/skills/)。
