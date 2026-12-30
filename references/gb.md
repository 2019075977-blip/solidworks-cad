# GB 机械制图实施细则

本项目默认毫米、1:1 模型、第一角投影。按交付地区、日期、合同与专业核对适用强制性要求和最新标准版本。下面列出检查动作及依据索引，不将内置尺寸参数当成标准条文。正式图纸使用获准标题栏和企业制图样板。

| 项目 | 实施和判据 | 依据 |
|---|---|---|
| 视图配置 | 先确定主视方向。第一角法俯视置于主视下，左视置于主视右。长对正、高平齐、宽相等。相同孔在各视图的投影中心按共同基准复算，剖切位置和箭头方向与剖面关联 | [GB/T 14692-2008](https://std.samr.gov.cn/gb/search/gbDetailed?id=OQ9xORF1%2BbE%3D&mode=p)、[GB/T 4458.1-2002](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=1B3AE836354647D640A592D775EDB683)、[GB/T 4458.6-2002](https://std.samr.gov.cn/gb/search/gbDetailed?id=71F772D79582D3A7E05397BE0A0AB82A) |
| 图纸 | A4 至 A0 的短长边为 210×297、297×420、420×594、594×841、841×1189 mm。优先使用合适标准比例，局部视图单独注明。图纸空间打印 1:1，模型空间窗口按比例换算，禁止以自适应打印冒充定比 | [GB/T 14689-2008](https://std.samr.gov.cn/gb/search/gbDetailed?id=lhrAdaabHgU%3D&mode=p)、[GB/T 14690-1993](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C111329A862219BCCCAAF32E14FF4CD0) |
| 图线和文字 | 可见轮廓粗实线，中心用细点画线，不可见轮廓细虚线，尺寸、引出线和剖面线用细线。样例采用 0.50/0.25 mm，纸面字高以 3.5 mm 为起点。剖面线在孔内中断，相邻件可换方向或间距。检查字库、直径符号、尺寸与引线交叠 | [GB/T 4457.4-2002](https://std.samr.gov.cn/gb/search/gbDetailed?id=2Z1fGS956m0&mode=p)、[GB/T 14691-1993](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=44F8A8E5B9D37004AB8445B42992B1BC)、GB/T 4457.5-2013 |
| 标题栏与明细表 | 按批准模板置于右下区域，核对图号、名称、材料或装配属性、主比例、版本、张次、单位、责任与日期。签字、审定及印章只能使用真实授权信息。明细栏项号、图号、数量与实际组件逐项对照 | [GB/T 10609.1-2008](https://std.samr.gov.cn/gb/search/gbDetailed?id=lgOCPlGYRAQ%3D&mode=p)、[GB/T 10609.2-2009](https://std.samr.gov.cn/gb/search/gbDetailed?id=kOoQdlPImGI%3D&mode=p) |
| 尺寸 | 用原生 DIMENSION 或 SW 的 DisplayDimension + Dimension。先定功能基准，分清定形、定位和总体尺寸，避免无意闭环、漏标和重复。数值从几何测量取得。禁止 TEXT 伪造、固定组码 1、隐藏真实尺寸、缩放因子欺骗、仅改显示块。允许动态前后缀保留 `<>`，如 Ø、孔数量及批准的公差带 | [GB/T 4458.4-2003](https://std.samr.gov.cn/gb/search/gbDetailed?id=cea9cUOkNBU%3D&mode=p) |
| 配合和线性公差 | 只有给出功能要求和依据才填公差。先确定孔轴、名义尺寸段及代号，再按有效公差表核实上、下偏差。Ø32 H7 示例中的 32 为实际几何，H7 为动态样式后缀。不得按记忆填极限偏差。用尺寸公差对象或 DIMTOL、DIMTP、DIMTM、DIMTDEC 表达给定偏差 | [GB/T 4458.5-2003](https://std.samr.gov.cn/gb/search/gbDetailed?id=71F772D7A186D3A7E05397BE0A0AB82A)、GB/T 1800.1、GB/T 1800.2 |
| 几何公差 | 核实受控要素、形位符号、是否为圆柱公差区、数值、材料条件和基准顺序。用 TOLERANCE 或 SW GTol 对象。C06 的中心孔轴线对安装平面 A 垂直度为 Ø0.05 mm。基准符号连接正确面，公差框不能用普通正文替代 | [GB/T 1182-2018](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C87A687A21B36E2F2D3A09BDF03DCA01) |
| 粗糙度 | 依据明确的表面和工艺条件，用有指向的表面结构符号块或 SFSymbol 表示。核对 Ra、Rz 等参数类型、单位、限值、取样条件和材料去除要求，不能相互猜算。C06 对指定表面示例使用 Ra 3.2 μm，不能据此给全图默认赋值 | [GB/T 131-2006](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=E83E2264601B94071763C2D0537B927A) |
| 螺纹 | 区分内外牙、旋向、牙距、公差带、有效长度、孔深与沉孔。示例两个 M12×1.75-6H 贯通内螺纹，端视图小径粗实圆、大径约 3/4 细实圆弧。剖视按材料边界表达，示意小径不是加工钻头选型。装饰螺纹与真实牙型分别验收 | [GB/T 4459.1-1995](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=026B5C6659F37FBE052E85E8C4C9D83E) |

### 必查的几何证据

- 真圆用 CIRCLE，圆弧用 ARC，斜投影椭圆用 ELLIPSE。折线只用于真实的直边与多边形轮廓。STL 是交换网格，不能作为精确圆或弧的验收依据。
- 读取尺寸定义点、测量值、所属样式和展示内容，再比对指定孔的圆心、半径、控制边与实际轴线。亮显尺寸与对象，确认标注依附关系。组码 42 或 “未重写” 单一证据均不足。
- 二维与三维交叉比较同一外形、孔数、孔距、孔径、基准及剖切区域。核对材料库与密度，区分理论质量和实物质量。核对签审前只称“草稿”或“示例”。
- 适用清单应按项目日期在 [全国标准信息公共服务平台](https://std.samr.gov.cn/) 查版本、替代关系和合同约定。核过标准号不等于逐条合规。
