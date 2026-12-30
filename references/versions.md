# 版本兼容与降级

用可获得的程序、程序集、许可证和一次最小任务决定路线。安装年份不证明某个接口在当前产品、语言包和补丁中一定可用。每次升级先运行一次最小样件，保存版本、返回码、重开证据，禁止以编译成功代替出图验证。

## AutoCAD 完整版 Windows

| 项目 | 2019 | 2025 |
|---|---|---|
| 内核与托管环境 | R23.0，.NET Framework 4.7，x64 | R25.0，.NET 8，目标 net8.0-windows，x64 |
| 编译 | `templates/Acad2019.csproj`，MSBuild 与对应开发包 | `templates/Acad2025.csproj`，.NET 8 SDK 或有目标包的兼容 SDK |
| 接口程序集 | 安装目录中的 AcMgd、AcDbMgd、AcCoreMgd | 使用 2025 的同名程序集，禁止混用 2019 DLL |
| COM | 本机已发现 `AutoCAD.Application.23`。查注册表，勿盲猜次版本 | 官方示例 `AutoCAD.Application.25.0`，仍须核对实际注册 |
| AutoLISP 与 SCR | 中文版经 CP936 测试，模板源文件保留 UTF-8。2019 宿主不可表示的字提前报错 | 先查 LISPSYS、加载位置和宿主实际脚本编码，再测试中文、空格路径、字体与打印机介质 |
| 实测边界 | Core Console 真机生成、重开和分窗通过，.NET 示例编译通过 | 使用 25.0.0 签名引用和 .NET 8 引用包编译，未在目标宿主加载 |
| 没有目标接口时 | 2D 原生 DXF 优先用 ezdxf，DWG、PDF 仍需合适宿主 | 同一离线路径。重编插件、测试小样，再切换生产任务 |

若某一 MCP 连接器只支持 2022 或更高版本，2019 明确跳过该连接器，可选 Core Console、原生 LISP、2019 版本 COM 或 ezdxf。没有统一的“全部 MCP 从某年起支持”规则。不得尝试降低安全策略以加载插件。安装多版本时指定 ACCORECONSOLE 和 ACADISO_DWT，注意当前驱动名称、CTB/STB、字体、外部对象启用器及代理对象。口令文件、签名图纸、专业扩展对象和云端协作文件必须核对实际授权。

参考 [Autodesk 托管兼容表](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Customization/files/GUID-A6C680F2-DE2E-418A-A182-E4884073338A.htm)、[2025 进程内与 COM](https://help.autodesk.com/view/OARX/2025/ENU/?guid=GUID-C8C65D7A-EC3A-42D8-BF02-4B13C2EA1A4B)、[LISPSYS](https://help.autodesk.com/view/ACD/2025/ENU/index.html?guid=GUID-1853092D-6E6D-4A06-8956-AD2C3DF203A3)、[SECURELOAD](https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-LT/files/GUID-541566C6-2738-49DD-87C3-C1490E924A02.htm)。

## SOLIDWORKS 桌面版，2022 至 2026

只以 `ISldWorks.RevisionNumber()` 的首段识别实际启动版本，同时记录服务包。不要把特征的内部创建版本号或文件格式号当作 COM 年版。按安装目录的 api/redist 引用编译。表中差别用于分流，不表示产品完整变更日志。

| 年版 | 主号 | 版本特性与决策 | 本包验证 |
|---|---:|---|---|
| [2022](https://help.solidworks.com/2022/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IPrimaryMemberFacePlaneIntersectionFeatureData~SetParameterFaces.html) | 30 | 基线选用 OpenDoc6、FeatureExtrusion3、AddComponents3、SaveAs。避免依赖更新版本的定义对象 | 使用 30.5.0.49 签名接口库编译和解析 A/B 任务 |
| [2023](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IMateControllerFeatureData~Initialize.html) | 31 | 新配合控制器初始化等接口按可用性选择。共享流程仍按固定变换定位 | 31.5.0 编译与参数验证 |
| [2024](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ICutListItem~CustomPropertyManager.html) | 32 | 可按新切割清单接口取属性。部分向前两版另存需有效订阅和兼容性检查。本包默认当前版本，不自动降版 | 32.1.0 编译与参数验证。另有 2019 的 27.3.0 兼容性回归 |
| [2025](https://help.solidworks.com/2025/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IRenderMaterial~KnurlAngle.html) | 33 | 新外观属性和增量接口仅在匹配类型库中使用。需 33.x 程序集复编，重测模板、属性和导出 | 33.0.0.5050 验签、双源码编译及 A/B 参数通过，桌面待验 |
| [2026](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.DAssemblyDocEvents_SolidBodyFolderReorderNotifyEventHandler.html) | 34 | 新装配事件和 SP 差异应能力探测。验证当前及前版另存设置，禁止自动替用户改默认版本 | 34.1.0.140 验签、双源码编译及 A/B 参数通过，桌面待验 |

原生建模在这五个版本均未实机验证。若签名或警告枚举变动，优先编译期分支、最低公共接口和小样回归。若 API 不存在，按授权评估 GUI 或原生宏，不能静默改模型语义。无主程序时采用 Open CASCADE 的 STEP、IGES、STL 路径。已有 SLDPRT、SLDASM、SLDDRW 没有可用原生宿主时，保留原件并列明缺项，不伪造文件。3DEXPERIENCE、Document Manager、PDM、Simulation、Motion、Toolbox、Routing 和其他附加模块各有独立能力与授权条件，不由普通桌面 COM 注册推断。

参考 [产品另存旧版限制](https://help.solidworks.com/2026/English/WhatsNew/c_wn2026_fundamentals_saving_previous_versions.htm)、[原生打开](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISldWorks~OpenDoc6.html)、[STEP 与 IGES 交换](https://help.solidworks.com/2026/english/SolidWorks/sldworks/t_reading_step_iges_acis_sw.htm)。
