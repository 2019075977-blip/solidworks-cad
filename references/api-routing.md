# SOLIDWORKS API 路由和脚本索引

[功能矩阵](functions.md) · [版本](versions.md) · [安全](safety.md) · [原生接口](native.md)

## 选路与验收

- 先执行 `sw.py doctor`，分别核实 COM、接口库、编译器、模板、可用许可、Python 几何内核和配套 AutoCAD。`ready` 只证明必要组件存在。
- 参数校验走 `sw.py check 任务.json`。有可用软件时 `build --mode both` 同时运行交换和原生路线，`--drawings required` 要求独立 CAD 工程图。没有 SOLIDWORKS 时选 `--mode neutral`，没有 AutoCAD 时加 `--drawings off`。仅需要原生文件用 `--mode native --only-native`。原生工程图缺尺寸或有重叠时只能交付为草稿。
- 交换模型的等效几何不代表 SOLIDWORKS 已有旋转、螺纹、配合等设计特征。只给了 STEP 的场景用 `from-step`，不反推螺距、加工公差、配合、材料或签名。固定视向为世界前视，完整圆弧使用解析图元，遇不支持的曲线停止该视图。
- 已有原生文件先取得包含依赖的工作副本。`export` 在输出目录的 work 下再复制目标文件并以只读方式打开，外部引用不会自动打包或重定向，必须盘点引用。源图摘要不变不等于所有引用都已核对。对于 PDM 网络库或含绝对引用的模型，先由用户提供批准的独立 Pack and Go 副本。

## 脚本清单

| 文件 | 入口和职责 |
|---|---|
| `scripts/sw.py` | `doctor / setup / check / check-api / build / inspect / from-step / export`。主调度和记录，保留 job.json、native-plan.json、report.json |
| `scripts/model.py` | `normalize / part / instances / fitting / bom`。尺寸、净距、轴向覆盖、同轴和明细 |
| `scripts/series.py` | `series.py 设计表.json 新文件夹`。只接受已知数值、变量、括号和加减乘除，拒绝函数调用或属性访问 |
| `scripts/solids.py` | `build / step / iges / read_step / read_iges / mesh / body_props / verify_positions / clash_test`。建实体及独立验证 |
| `scripts/sheets.py` | `drawing_jobs / projected / Conic / axial / general_views`。精确圆弧与椭圆、第一角法配套图、明细与剖切 |
| `scripts/viewer.py`、`assets/viewer.html`、`assets/raster.js`、`scripts/poster.cjs` | 内嵌实际 STL 的离线预览，分解滑块只改变显示坐标。Node.js 22.2+ 可额外产生静态 PNG |
| `scripts/book.py` | `book.py 项目目录A 项目目录B -o 新图册.pdf`，按项目和图号汇编配套 PDF，校核页面尺寸、页数和书签 |
| `scripts/native.py` | `detect / compile_runner / invoke / verify`，用目标版本的组件编译后启动原生进程，复核文件及失败状态 |
| `scripts/Native.cs` | `validate / run / reopen`，独立 COM 会话、原生参数拉伸、固定装配、图纸和文件重开。用 GetOverride 检查覆盖，读取 SystemValue、质量及干涉数 |
| `scripts/sw_probe.py` | `sw_probe.py 文件`，要求本机 COM 与 pywin32。按只读方式重开原生副本，按类型回读数量、质量、视图、显示尺寸和组件变换 |
| `scripts/api_runner.py` | `plan / review / status`。只处理已审阅的现场载荷与其独立回读 |

## 模板选择

[ComExport.py](../templates/ComExport.py) 为 Python COM，[SwApi.cs](../templates/SwApi.cs) 为类型化 C# 独立程序。前者引擎为 python，后者 sw-csharp。输入均为单件工作副本 part.SLDPRT，目标为 part.step。以已知的名义尺寸和解析体积填写输出断言，不能采用未验证输出倒填。模板改成实际任务后重新走本人批准。只读 [ReadOnly.bas](../templates/ReadOnly.bas) 用于 SOLIDWORKS VBA 编辑器，先备份与审批，用户加载至标准模块，在选集为空的副本上运行。它只读树和质量，不保存。无法启用宏时保留源码，禁止降低安全策略。

[neutral_ring.py](../templates/neutral_ring.py) 与 [审批请求](../templates/request.json) 展示单次授权的交换体扩展。理论体积 6400π mm³。样例没有源文件，真实任务应列出 inputs。通用程序只验证在 expect 声明且已实现的字段。专用仿真文件、运动、PDM 和云端回执无通用验证器，先写专用验证方法并另审。

## 版本和第三方软件

Python 3.12 x64 和 [依赖文件](../requirements.txt) 为交换流程的验证组合。`sw.py setup` 创建工作目录内的 .solidworks-runtime。原生程序检查使用 `check-api` 指定受信任的 api/redist，不能用其他插件附带的未知 DLL。优先检查已安装的对应接口库，旧库缺枚举时按能力探测，详见版本表。

- [Simulation 研究管理](https://help.solidworks.com/2025/English/api/swsimulationapi/SolidWorks.Interop.cosworks~SolidWorks.Interop.cosworks.ICWStudyManager_members.html) 和 [运动研究类型](https://help.solidworks.com/2025/English/api/swmotionstudyapi/SolidWorks.Interop.swmotionstudy~SolidWorks.Interop.swmotionstudy.IMotionStudyManager~GetMotionStudy.html) 分开判断。先确认插件可用、许可证、研究类型、配置、工况和计算资源。没有许可不调用求解。
- [PDM 文件锁](https://help.solidworks.com/2026/english/api/epdmapi/EPDM.Interop.epdm~EPDM.Interop.epdm.IEdmFile5~LockFile.html) 会改变共享状态。默认只读，签入签出和迁移须另批。未授权时只给调用计划，禁止自动写库。
- [Toolbox 安装与共享库](https://help.solidworks.com/2026/english/SolidWorks/toolbox/t_installing_toolbox.htm) 按产品许可和数据库配置检查。先核对标准件号，再将允许的副本纳入工程，禁止用通用脚本更改共享库。
