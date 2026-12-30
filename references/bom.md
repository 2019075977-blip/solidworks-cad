# 工程 BOM 规则

## 主数据与证据

按项目选定 BOM 类型、配置和版次。默认交付**静态顶层设计 BOM**。工程设计清单、制造分解、采购合并和 ERP 物料主数据口径不同，关闭项、替代件、损耗、焊件切割长度、虚拟件和外购件要另核。没有给定的材料、物料编码、供应商、价格和签审人一律不猜。

| 字段 | 取值与校验 |
|---|---|
| 序号、图号、名称、版次 | 用图号作为本版唯一键，组件变体需不同图号。参数中给出零件独立版次。未给时示例继承装配版次并列为待核。禁止把不同配置静默合并 |
| 数量和单位 | 从实例计数，数量为正，默认按件。结构中每个实例保留唯一标签和位置。不同单位不得合并。出现数量为零的未装配零件列为待核 |
| 规格、材料、标准、来源 | 区分外形尺寸和采购规格。图中颜色不代表材质。自制、外购、标准件或借用按有效来源填写，未定项须说明 |
| 密度、体积、理论质量 | 体积来自 STEP 真实实体。单重 kg = mm³ × kg/m³ ÷ 10⁹。总重按装配数量累加。只要有实际用件缺密度，总重保持未计算。不得把未知量当零。Excel 修改密度仅用于复核，正式变更要改参数重新出图 |
| 热处理、表面处理、图纸索引、备注 | 来源应为图纸、技术文件或受控物料库。无处理也要有明确依据。缺失项进入待核清单。签发时检查图纸链接、变更记录和获批版次 |

## CAD 提取

`cad_bom.py` 可读取有实际属性的顶层 INSERT 或本包 A3 配套明细，写 CAD-BOM.csv、CAD-BOM.json。以 `--block` 指定每种需要提取的真实块名。字段为 PART_NO、NAME、QTY、UNIT、MATERIAL、SPEC、REV、SOURCE。缺数量按单插入 1 件，阵列乘行列数。存在重复标签、同图号不同属性、非正整数数量、缺少指定块时拒绝合并。嵌套块、动态匿名块、外参、MINSERT 的复杂场景需先盘点并另作验证，不可把所有 INSERT 一概计为物料。

```powershell
& $py -B "$a\scripts\dxf_ops.py" make "$a\assets\bom-blocks.json" '.\属性样图.dxf'
& $py -B "$a\scripts\cad_bom.py" '.\属性样图.dxf' '.\CAD清单' --block ITEM
& $py -B "$a\scripts\cad_bom.py" '.\装配A\二维工程图\FL-100\FL-100.dxf' '.\明细对账' --table-scale 1:1 --compare '.\装配A\BOM\BOM.json'
```

第一份样图的 3 个 ITEM 块应汇总为 P-101 共 1 件、P-102 共 6 件。表格模式只适用于配套 1 至 6 行固定布局。程序核对序号格、图号、名称和数量。缺少材料列时从受控模型或明细表补充，禁止假设图号等于物料编码。

## 三维生成与两版对比

`sw.py build` 在交换模型回读通过后生成 `BOM/BOM.csv`、`BOM/BOM.json`、`BOM/instances.csv` 和 `BOM/核对记录.md`。根目录 `零件明细.csv` 是输入估算表。校核请看 BOM 子目录，不能拿估算表代替回读。输入每个零件可增加如下对象，所有文本都应改成实际值。

```json
{
  "material": "待定",
  "density_kg_m3": 7850,
  "bom": {
    "revision": "B",
    "source": "待定",
    "material_standard": "待定",
    "heat": "待定",
    "finish": "待定",
    "note": "给定密度只作演示，待材料确认"
  }
}
```

```powershell
& $py -B "$s\scripts\bom.py" build '.\装配A' '.\再核一次A'
& $py -B "$s\scripts\bom.py" diff '.\装配A\BOM\BOM.json' '.\装配B\BOM\BOM.json' '.\变更.csv'
```

比较前核对同一项目与同一 BOM 口径。差异按图号列新增、移除、变更、未变。查看规格、数量、材料、标准、体积、密度、来源和处理变化。图纸换版或技术条件变更仍需人工对照版次与变更单。S06 的 5 行中应有 3 行变化，数量均为 10，A 到 B 理论总质量增加约 0.10469646 kg。

## SOLIDWORKS 原生路线

已安装可用的桌面版时，原生装配读取 `GetComponents(true)` 的顶层实例，排除抑制和 ExcludeFromBOM 项，按文件与引用配置汇总到 `*-native-bom.json`。没有指定模板不会擅自插入表。使用 `--bom-template` 指定已批准的单个顶层模板，关联三视图将尝试调用 [IView.InsertBomTable4](https://help.solidworks.com/2024/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IView~InsertBomTable4.html)，回读 [IBomTableAnnotation.GetComponents2](https://help.solidworks.com/2022/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IBomTableAnnotation~GetComponents2.html)。核对每行关联实例与配置，查重开日志中的 BOM_TABLE_VERIFIED。原生表仍需人检零件编号、实际显示值、表格位置、遮挡和气泡关系。该分支只通过编译验证，未在本机 SW 中运行。

```powershell
& $py -B "$s\scripts\sw.py" build '.\系列\A.json' --mode native --only-native --bom-template '.\样板\顶层.sldbomtbt' -o '.\原生-带表'
```

## 放行前

任一图号、关联实例、数量、单位、版次或关键材料不一致，一律不能出采购单或制造放行文件。Excel 和 CSV 不能自动写入 PDM、ERP、采购或共享 Toolbox。工程负责人还需确认材料覆盖、质量依据、外推件、加工余量、外检、追溯、发放版次、工艺与审批记录。
