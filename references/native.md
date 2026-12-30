# 运行环境和原生接口

## 环境

先运行 `python $sw doctor`。检测与执行分离，只有原生任务会尝试连接 SOLIDWORKS。命令默认从当前工作目录及技能相邻目录找 `.solidworks-runtime`。只在可信项目中使用已创建的解释器。

- 参数检查只需标准 Python 3.10+。示例交换模型使用 Windows x64 Python 3.12 与 [cadquery-ocp-novtk 7.9.3.1.1](https://pypi.org/project/cadquery-ocp-novtk/7.9.3.1.1/)。`python $sw setup` 使用 venv 和 pip 的 `--python` 选项，下载二进制包，不修改全局依赖。已有可用环境可以直接调用其 Python 或指定环境变量 `SW_CAD_PYTHON`。可选 Node.js 22.2+ 用于生成静态 PNG。离线 HTML 预览本身只需支持 Canvas 的现代浏览器。
- 交换模型与配套图相互独立。若没有自动检测到 `autocad-skill`，可用环境变量 `AUTOCAD_PLOT_SCRIPT` 指向已安装的可信 `scripts/cad.py`。同时需要许可可用的 AutoCAD Core Console、DWT、DWG To PDF.pc3、monochrome.ctb、仿宋和 Poppler。没有此环境时可用 `--drawings off` 只出交换模型。若原生 CAD 可用，仍可以从 SOLIDWORKS 生成工程图。
- 原生流程需要已安装并可用的 Windows 桌面版 SOLIDWORKS、COM 注册 `SldWorks.Application`、.NET Framework 4.x 的 64 位 csc.exe 以及匹配版本的两个接口库 `SolidWorks.Interop.sldworks.dll`、`SolidWorks.Interop.swconst.dll`。从 SOLIDWORKS 安装目录的 `api\redist` 查找，或用 `--interop` / `SOLIDWORKS_API` 指向该目录。不要从图纸附件加载未知 DLL。技能不携带达索软件、许可证、DLL 或商业样板。
- 需要空白公制零件和装配体样板。零件样板的第一个基准面应为前视 XY 面且正向为 +Z。工程图使用单页样板，无预设视图，按项目要求准备图框和标题栏属性链接。默认用本机模板，也支持 `--part-template`、`--assembly-template`、`--drawing-template` 指定 PRTDOT、ASMDOT、DRWDOT。新建文件会写入图号、名称、DrawingNo、Description、Revision、MaterialNote 等自定义属性。若标题栏仍为空，先核对模板链接及其取值对象。

## 原生重建与导出

以下命令中 `$sw` 指 `scripts\sw.py`。对已有参数任务执行时使用 `job.json`。`native-plan.json` 只是标准化的中间数据，不可代替原始请求传给 `build`。

```powershell
python $sw build '.\job.json' --mode native -o '.\原生结果'
python $sw build '.\job.json' --mode native --only-native --drawing-template '.\样板\机械A3.drwdot' -o '.\原生模型'
python $sw export '.\零件.SLDPRT' --configuration '标准' --make-drawing -o '.\导出'
python $sw export '.\待处理文件夹' -o '.\批量导出'
python $sw check-api '.\job.json' --interop 'C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist'
```

`check-api` 只临时编译 C#、解析任务并复算截面积、长度、体积、矩阵和引用，不加载 CAD。编译成功不代表已产生原生文件。`build --mode native` 调用 C# 程序创建拉伸特征、零件、固定装配和关联三视图，并导出三维或二维交换格式。默认尝试自动约束和导入已标记的模型尺寸。`--simple-sketch` 可在自动约束不适合时关闭此操作，保留可编辑草图，但要明确标记待补约束和尺寸。

`export` 仅读取给定原生文件或当前文件夹第一层。零件、装配输出 STEP 和 STL，可使用 `--make-drawing` 创建并保存关联工程图草稿和二维导出。现有工程图输出全图纸 PDF，每张单独输出 DWG、DXF，顺序在原生日志中。指定配置仅用于模型。不要把一批含同名图纸和模型的输出混在同一目录。保留原始引用的完整文件夹结构。

## 保护与验收

- 创建独立 COM 会话，检测进程 ID 和已打开文档数。若只能绑定用户正在使用的会话，不直接改动它。源图以只读、静默方式打开，按源文件目录查找参照。记录输入文件摘要并在完成后复查。遇缺少引用、读入错误、未找到配置或重建失败先查源图，不能用空白图代替。
- 导出前明确激活对应文档并清选。STL 请求二进制毫米、保留原点和单文件装配。多页 DWG/DXF 请求逐页导出。记录并在 finally 中尝试恢复改动过的设置。原生转换期间避免并发修改选项或强行结束进程。日志标有恢复失败时核查导出设置。
- 新件校核实体数、体积与各轴极值，装配检查组件数量、路径、变换和固定状态。工程图检查页幅、投影、视图轮廓和引用，读取尺寸数量。原生文件检查复合文档头，PDF 有 pdfinfo 时校核总页数。文件头不证明可重建。正式使用前在目标版本重开，确认无悬空标注、错位视图和断开引用。对原生视图和独立 CAD 图分别审查。
- 原生结果和异常记录位于 `SOLIDWORKS/native-report.json` 和 `native.log`。失败时保留产生的文件供诊断，状态必须注明部分成功。演示几何不代表已建立特定公差、材料数据库、装配约束、运动或强度分析。

## 官方接口入口

- [独立 C# 应用](https://help.solidworks.com/2026/English/api/sldworksapiprogguide/GettingStarted/Visual_C__Standalone_and_Add-in_Applications.htm)、[OpenDoc6](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISldWorks~OpenDoc6.html)、[SaveAs](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDocExtension~SaveAs.html)
- [草图约束](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchManager~FullyDefineSketch.html)、[拉伸特征](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~FeatureExtrusion3.html)、[多组件坐标变换](https://help.solidworks.com/2023/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IAssemblyDoc~AddComponents3.html)
- [第一角法](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IDrawingDoc~Create1stAngleViews2.html)、[第三角法](https://help.solidworks.com/2024/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IDrawingDoc~Create3rdAngleViews2.html)、[插入模型标注](https://help.solidworks.com/2025/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IDrawingDoc~InsertModelAnnotations3.html)、[DXF/DWG 多页设置](https://help.solidworks.com/2023/English/api/swconst/FileSaveAsDXFOptions.htm)
