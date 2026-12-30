# 机械制图和验收

## 先确定适用依据

按项目专业、用途、地区和约定版本在[全国标准信息公共服务平台](https://std.samr.gov.cn/)核对状态和替代关系。把可执行指标转成参数、装配检查、样板和出图规则。`standards` 只记录依据，不会验证完整条文。产品特定要求需核对适用标准全文、图纸技术条件和批准模板。缺失依据先标为待定，勿套用示例值。

| 核对内容 | 参考入口 |
|---|---|
| 机械 CAD 规则、幅面、比例 | [GB/T 14665-2012](https://std.samr.gov.cn/gb/search/gbDetailed?id=zx%2FHkmvc2n0%3D&mode=p)、[GB/T 14689-2008](https://std.samr.gov.cn/gb/search/gbDetailed?id=lhrAdaabHgU%3D&mode=p)、[GB/T 14690-1993](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C111329A862219BCCCAAF32E14FF4CD0) |
| 图线、视图、剖视 | [GB/T 4457.4-2002](https://std.samr.gov.cn/gb/search/gbDetailed?id=2Z1fGS956m0&mode=p)、[GB/T 4458.1-2002](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=1B3AE836354647D640A592D775EDB683)、[GB/T 4458.6-2002](https://std.samr.gov.cn/gb/search/gbDetailed?id=71F772D79582D3A7E05397BE0A0AB82A) |
| 尺寸、公差配合、几何公差 | [GB/T 4458.4-2003](https://std.samr.gov.cn/gb/search/gbDetailed?id=cea9cUOkNBU%3D&mode=p)、[GB/T 4458.5-2003](https://std.samr.gov.cn/gb/search/gbDetailed?id=71F772D7A186D3A7E05397BE0A0AB82A)、[GB/T 1182-2018](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C87A687A21B36E2F2D3A09BDF03DCA01) |
| 标题栏、明细栏 | [GB/T 10609.1-2008](https://std.samr.gov.cn/gb/search/gbDetailed?id=lgOCPlGYRAQ%3D&mode=p)、[GB/T 10609.2-2009](https://std.samr.gov.cn/gb/search/gbDetailed?id=kOoQdlPImGI%3D&mode=p) |

## 核验顺序

1. **设计语义**　用图号对应图名、特征清单、视图和基准。逐个复算孔径、孔坐标和壁厚。尺寸冲突先找设计依据。审查装配尺寸链、同轴、肩部定位和极限配合，按要求补充粗糙度、材料、热处理、基准和几何公差。检查尺寸能定义形状和定位，避免重复标注及不必要的封闭尺寸链。
2. **三维几何**　`check` 做输入校核。`build` 的交换流程按解析体积校验实体，回读 STEP 后复核每个实体包围盒和体积、顶层组件数量及几何有效性。装配先筛包围盒，再对候选对求交，忽略接触面和微小数值误差。正体积交叠阈值 0.000001 mm³，方向包围盒筛选容差 0.0000001 mm。上述均为计算阈值，不能解释为制造公差。压配或预紧的设计干涉需要单独分析。运动行程、变形、载荷、螺纹、强度和密封不在此检查内。
3. **交换网格**　STL 不自带单位，按毫米解释。脚本检查单件网格边方向配对、三角片数、文件长度和封闭体积，体积相对误差门槛为 0.2%。装配 STL 按多个外壳预览，不能据此假定已融合。加工前优先以已核对的原生或 STEP 实体为准。预览来自 STL，分解滑块只改变显示位置。
4. **二维表达**　配套图由 `autocad-skill` 在模型空间绘制，标题栏为示例。法兰主视与剖面、标准单段或两段回转件、两行两列以内的同径板孔优先使用专用视图。通用回退视图来自 STEP 的消隐投影，直线、圆、圆弧和椭圆以解析图元表达，非共线样条会阻断该投影视图。用作加工图前补充准确几何和细节尺寸。总装剖面应核对剖切位置、穿过实体时的线型、相邻件填充、序号、数量及剖切例外。原生工程图由 SOLIDWORKS 生成关联三视图，不自动继承独立 AutoCAD 图的剖面、文字、明细和全部尺寸。
5. **验收与交付**　检查输出清单、页数、字体、线宽、中文和直径符号。按 100% 实际大小核对纸张和已知长度，检查 DWG、DXF 的真实比例。对照三维装配、`零件明细.csv` 和装配图零件序号。需要正式发放时按批准的图框、专业要求和签审流程复核，不能伪造签字或印章。记录每项核验结果、尚未执行项及依据。
