# SOLIDWORKS 功能清单与实施矩阵

P0 必须、P1 重要、P2 长尾。L1 为现成流程，L2 是可审阅模板，L3 需按具体任务新写代码并经本人批准。组合行的状态仅指明确列出的子集。模板或命令存在不等于已执行。命令入口放在 `scripts/`，模板在 `templates/`。扩展任务遵守 [API 路由](api-routing.md) 及 [安全规则](safety.md)。没有独立验收器或许可时只交付待验证实现。

| ID | 功能域 | 代表命令 / API | 实现层 | 脚本或模板入口 | 怎么验收 | 优先级 | 证据和边界 |
|---|---|---|---|---|---|---|---|
| S01 | 打开、只读、重建 | ISldWorks.OpenDoc6 / ActivateDoc3 / IModelDoc2.ForceRebuild3 | L1 | Native.cs ExportSource、native.py invoke | 配置、警告位、文档路径、源文件摘要和重建布尔值 | P0 | 已编译，待实机 |
| S02 | 模板、单位与另存 | ISldWorks.GetDocumentTemplate / NewDocument / IModelDocExtension.SaveAs | L1 | Native.cs Template、Save、ReadBack | 检查公制单位、保存返回码、重启会话及引用 | P0 | 已编译，待实机 |
| S03 | 草图基准和轮廓 | IFeature.Select2 / ISketchManager.InsertSketch / CreateCornerRectangle / CreateCircleByRadius | L1 | Native.cs FirstPlane、Extrude | 平面方向、草图状态、实体包围盒、中心位置 | P0 | 原生已编译 |
| S04 | 草图实体与三维草图 | ISketchManager.CreateLine / CreateArc / CreateSpline / CreateEllipse / Insert3DSketch | L3 | api_runner.py + SwApi.cs 扩展 | GetSketchSegments 计数、端点、法向、轮廓闭合 | P1 | 按任务审阅 |
| S05 | 草图约束 | ISketchRelationManager.AddRelation / IModelDoc2.SketchAddConstraints / FullyDefineSketch | L1/L3 | Native.cs Extrude、api_runner.py | GetConstrainedStatus、关系类型、剩余自由度和冲突 | P0 | 部分已编译 |
| S06 | 草图尺寸和驱动关系 | IModelDoc2.AddDimension2 / AddHorizontalDimension2 / IDimension.SetSystemValue3 | L3 | api_runner.py + SwApi.cs 扩展 | 目标配置 SystemValue，增量改参后实体长度同步 | P0 | 按任务审阅 |
| S07 | 草图编辑与图块 | ISketchManager.SketchTrim / SketchOffset2 / CreateLinearSketchStepAndRepeat / MakeSketchBlockFromSelected | L3 | api_runner.py + ComExport.py 扩展 | 轮廓数、阵列间隔和块实例数量 | P1 | 按任务审阅 |
| S08 | 参考几何与曲线 | IFeatureManager.InsertRefPlane / IModelDoc2.InsertCoordinateSystem / InsertCompositeCurve | L3 | api_runner.py + SwApi.cs 扩展 | 平面法向、距离、轴线相交、曲线端点 | P1 | 按任务审阅 |
| S09 | 拉伸凸台与贯穿孔 | FeatureExtrusion3 / BRepPrimAPI_MakeCylinder / BRepAlgoAPI_Cut | L1 | Native.cs Extrude、solids.py build_part | 单实体、截面面积乘高度、通孔轴坐标 | P0 | 交换实测，原生编译 |
| S10 | 拉伸切除与薄壁 | IFeatureManager.FeatureCut4 / FeatureExtrusionThin2 | L3 | api_runner.py + SwApi.cs 扩展 | 切除体积、方向、终止面、壁厚、作用体 | P1 | 按任务审阅 |
| S11 | 回转及回转切除 | IFeatureManager.FeatureRevolve2 / FeatureRevolveCut2 | L1/L3 | model.py turned、Native.cs 分段拉伸，原生旋转用 api_runner.py | 直径、轴段长度、同心与净体积，旋转特征另查树 | P0 | 等效阶梯回转件实测 |
| S12 | 扫描与放样 | CreateDefinition(swFmSweep) / ISweepFeatureData / InsertProtrusionBlend2 | L3 | api_runner.py + SwApi.cs 扩展 | 路径方向、截面数量、导引线交点与体积 | P1 | 按任务审阅 |
| S13 | 圆角、倒角、抽壳、拔模 | IFeatureManager.InsertFeatureChamfer / IModelDoc2.FeatureFillet3 / InsertFeatureShell / IFeatureManager.InsertMultiFaceDraft | L3 | api_runner.py + SwApi.cs 扩展 | 边集、恒定或变半径、最小壁厚与面数 | P1 | 按任务审阅 |
| S14 | 筋、加强结构与包覆 | IFeatureManager.InsertRib / InsertWrapFeature | L3 | api_runner.py + SwApi.cs 扩展 | 中面位置、端部、拔模方向、重建结果与厚度 | P1 | 按任务审阅 |
| S15 | 孔向导与螺纹 | IFeatureManager.HoleWizard5 / CreateDefinition(swFmCosmeticThread / swFmSweepThread) | L3 | api_runner.py + SwApi.cs 扩展 | 查规格库、孔深、内外螺纹、螺距和装饰或真实牙型区别 | P0 | 需版本与标准库 |
| S16 | 线性、环形阵列 | FeatureLinearPattern5 / FeatureCircularPattern5 / model.instances | L1/L3 | model.py part、instances，api_runner.py | 计入种子、孔中心、等分角、跳过实例及总数 | P0 | 几何阵列实测 |
| S17 | 镜像、缩放与变形 | IFeatureManager.InsertMirrorFeature2 / InsertScale / InsertFlexFeature | L3 | api_runner.py + SwApi.cs 扩展 | 镜像面两侧距离、外形比例、合并状态 | P1 | 按任务审阅 |
| S18 | 多实体、分割与布尔 | IPartDoc.GetBodies2 / IBody2.Operations2 / BRepAlgoAPI_Fuse / Common | L1/L3 | solids.py boolean、clash_test，api_runner.py | 体积守恒、子体数量、无效体与交叠体积 | P1 | 交换布尔实测 |
| S19 | 曲面建模 | IModelDoc2.InsertPlanarRefSurface / InsertOffsetSurface / InsertLoftRefSurface2 / IFeatureManager.InsertSweepSurface3 | L3 | api_runner.py + SwApi.cs 扩展 | 曲面面积、边界回路、相切和连续性 | P1 | 要求曲面验收器 |
| S20 | 曲面修补缝合与加厚 | IFeatureManager.InsertSewRefSurface / IModelDoc2.InsertExtendSurface / FeatureBossThicken2 | L3 | api_runner.py + SwApi.cs 扩展 | 开放边数量、间隙、法向和封闭体积 | P1 | 要求拓扑验收器 |
| S21 | 钣金折弯与展开 | InsertSheetMetalBaseFlange2 / InsertSheetMetalHem2 / IModelDoc2.SetBendState / IPartDoc.ExportToDWG2 | L1/L3 | Native.cs FlatPattern、flat_check.py、laser.py unfold | 板厚、折弯半径、K 因子、折线数量、展开外形和单位 | P1 | U 罩实测，SW 展开仅编译 |
| S22 | 焊件与型材切割清单 | InsertWeldmentFeature / InsertStructuralWeldment4 / IBodyFolder.UpdateCutList | L1/L3 | industrial.py frame、shop_draw.py、api_runner.py | 型材库路径、切割长度、修剪端及分组数量 | P1 | 下料表实测，原生焊件需型材库 |
| S23 | 装配、插入及定位 | IAssemblyDoc.AddComponents3 / FixComponent / IComponent2.Transform2 | L1 | Native.cs MakeAssembly、VerifyAssembly，solids.py xde | 实例 ID、4×4 变换的 16 值、原点、数量、固定状态 | P0 | 交换实测，固定装配编译 |
| S24 | 装配配合与自由度 | IAssemblyDoc.AddMate5 / CreateMateData / CreateMate | L3 | api_runner.py + SwApi.cs 扩展 | 配合类型、翻转、抑制状态、剩余自由度和运动范围 | P0 | 不从固定位置推断 |
| S25 | 干涉与间隙 | IAssemblyDoc.InterferenceDetectionManager / GetInterferences / Common | L1 | fit_readback.py、Native.cs VerifyAssembly、model.py fitting、solids.py clash_test | 孔同轴、轴向覆盖、直径差、交叠对数与体积 | P0 | 静态圆柱面复测，运动配合待实机 |
| S26 | 爆炸图与分解 | IAssemblyDoc.CreateExplodedView / ShowExploded2 / GetExplodedViewNames2 | L1/L3 | viewer.py、raster.js，原生用 api_runner.py | 显示位移、复位坐标与原装配相符，原生步骤另验 | P1 | 仅离线预览实测 |
| S27 | 组件替换与打包 | IAssemblyDoc.ReplaceComponents2 / IModelDocExtension.GetPackAndGo / SavePackAndGo | L3 | api_runner.py + ComExport.py 扩展 | 清单路径、缺件、外链、配置和替换前后配合 | P1 | 需完整项目副本 |
| S28 | 工程图三视图与投影 | IDrawingDoc.Create1stAngleViews2 / Create3rdAngleViews2 / IView.GetOutline | L1 | Native.cs MakeDrawing、sheets.py general_views | 视图数、投影、纸幅、比例、对正和模型引用 | P0 | 第一角配套图实测 |
| S29 | 剖视、局部、辅助视图 | IDrawingDoc.CreateSectionViewAt5 / CreateDetailViewAt4 / CreateAuxiliaryViewAt2 | L1/L3 | sheets.py axial、turned，api_runner.py | 剖切方向、填充区、剖面线和局部比例 | P0 | 独立配套图实测 |
| S30 | 工程图尺寸与模型项目 | InsertModelAnnotations3 / IDisplayDimension.GetOverride / IDimension.SystemValue | L1 | Native.cs InspectViews、sw_probe.py | 无悬空、无覆盖、实测值与几何相符，显示单位另核 | P0 | 原生编译 |
| S31 | 形位公差、粗糙度、焊接 | IModelDoc2.InsertGtol / IView.GetGTols / IModelDocExtension.InsertSurfaceFinishSymbol3 | L3 | api_runner.py + SwApi.cs 扩展 | 公差区、基准顺序、引线、粗糙度参数和焊接尺寸 | P0 | 必须逐项校审 |
| S32 | 明细表、气泡和孔表 | IView.InsertBomTable4 / InsertHoleTable3 / IBomTableAnnotation | L1/L3 | fit_readback.py、bom.py、bom_excel.py、Native.cs CheckBom | 核对组件数、图号、序号、质量与变更，原生表需实机 | P0 | 清单对账，原生表待实机 |
| S33 | 材料、质量、重心与惯量 | IPartDoc.SetMaterialPropertyName2 / GetMaterialPropertyName2 / CreateMassProperty / IBody2.GetMassProperties | L1/L2/L3 | solids.py body_props、sw_probe.py、ReadOnly.bas | 体积、表面积、密度、质心、惯量单位，核对材料库 | P0 | 给定密度实测，库材料待审 |
| S34 | 自定义属性与图框 | ICustomPropertyManager.Add3 / Get6 / ISheet.SetProperties2 | L1/L3 | Native.cs SetIdentity、MakeDrawing，api_runner.py | 链接来源、配置名、张次、比例及空字段 | P1 | 原生编译 |
| S35 | 配置、系列零件与设计表 | IConfigurationManager.AddConfiguration2 / ShowConfiguration2 / IDesignTable.EditTable2 | L1/L3 | series.py、Native.cs ExportSource，api_runner.py | 配置激活、A/B 两版本尺寸及质量，内嵌表另验 | P0 | 外部设计表实测 |
| S36 | 方程式、全局变量与参数 | IEquationMgr.Add3 / EvaluateAll / IDimension.SetSystemValue3 | L1/L3 | series.py compute、expand，api_runner.py | 用两组数据复核依赖尺寸，禁任意表达式求值 | P0 | 受限算术实测 |
| S37 | STEP、IGES、STL 导出 | IModelDocExtension.SaveAs / STEPCAFControl_Writer / IGESControl_Writer / StlAPI_Writer | L1 | Native.cs ModelFormats、solids.py step / iges / mesh | STEP 层次、IGES 体积、三角面闭合与体积偏差 | P0 | 交换实测 |
| S38 | DWG、DXF、PDF 与多页 | IDrawingDoc.ActivateSheet / SaveAs / swDxfMultiSheetOption | L1 | Native.cs DrawingFormats、native.py verify、book.py | 实际页数、文件头、页面尺寸、原生标注与重开结果 | P0 | CAD 路线实测，SW 编译 |
| S39 | 外来模型与诊断 | IPartDoc.ImportDiagnosis / ISldWorks.LoadFile4 / STEPCAFControl_Reader | L1/L3 | sw.py from-step、inspect，api_runner.py | 实体数、坐标、外形、缺失引用、是否保留特征 | P1 | STEP 实测 |
| S40 | 仿真算例 | ISldWorks.GetAddInObject / ICWStudyManager.GetStudy / ICWStudy.RunAnalysis | L3 | api_runner.py + SwApi.cs 扩展 | 先确认研究类型、材料、载荷与网格，再核收敛和单位 | P2 | 未授权不求解 |
| S41 | 运动与机构 | IModelDocExtension.GetMotionStudyManager / IMotionStudyManager.GetMotionStudy / IMotionStudy.Calculate | L3 | api_runner.py + SwApi.cs 扩展 | 时间范围、约束、驱动、步长和位移曲线，不能以静态图替代 | P2 | 需 Motion 授权 |
| S42 | PDM 与工作流 | IEdmVault5.LoginAuto / GetFileFromPath / IEdmFile5.LockFile / UnlockFile | L3 | api_runner.py + SwApi.cs 扩展 | 库名、版本、状态、锁持有人及审批回执 | P2 | 默认只读，禁止擅自签入 |
| S43 | Toolbox 与标准件 | ISldWorks.ImportToolboxItem / IComponent2.ReferencedConfiguration | L3 | api_runner.py + ComExport.py 扩展 | 数据库版本、规格、配置、标准件号及 BOM 数量 | P2 | 需企业库，禁止改共享库 |
| S44 | 电气、管路与设计扩展 | ISldWorks.GetAddInObject / SOLIDWORKS Routing / Electrical API | L3 | api_runner.py + SwApi.cs 扩展 | 插件授权、线路连通、弯曲半径和线缆清单 | P2 | 按插件 SDK 开发 |
| S45 | 显示、渲染与网格 | IModelDoc2.ShowNamedView2 / ViewZoomtofit2 / STL 网格 | L1/L3 | viewer.py、assets/raster.js、poster.cjs | 可见三角片、组件显隐、分解复位，灯光材质另验 | P1 | 像素测试，未实点 |
| S46 | 二次开发与事件 | ISldWorks.RunMacro2 / COM / VBA / C# / ISwAddin.ConnectToSW | L1/L2/L3 | check_versions.py、sw.py check-api、api_runner.py、ReadOnly.bas、SwApi.cs | 接口签名、隔离进程、批准记录、重开后对比与选项恢复 | P0 | 2019、2022–2026 分版验签编译，运行另核 |
