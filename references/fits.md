# 从 STEP 实测配合与清单 / Measured fits and BOM

在有装配检查规则的中性模型任务中，sw.py 会读回 STEP 的实例树与实例坐标系，逐个读取该实例变换后的实体。通过圆柱面位置、方向、内外表面、轴向起止范围和直径复核每组配合。表面不连续、孔心偏移、实例掉换、轴向不足或超出间隙范围均应停止。仅处理本技能声明的垂直通孔及绕 Z 旋转的同轴圆柱段。多体、嵌套、倾斜、螺旋与运动约束须单独验收。

```powershell
& $py -B scripts/quick.py flange-B out/fit-B
& $py -B scripts/fit_readback.py out/fit-B/job.json out/fit-B/result/三维模型/FL-100.step
```

计数应为 6 对对正孔、12 个销孔配合和 2 个导套配合。直径间隙均为 0.2 mm，偏心在数值容差内。查看 result/report.json 中的 fit_readback。实测静态装配不会产生 SOLIDWORKS 配合特征，native_mates_verified 保持 false。

若已有 Native.cs 生成的顶层原生零件清单，再加 --native-json 文件路径及 --design-bom 文件路径。只对同一项目、同一版次的清单执行。程序逐一核对文件名、非空配置、每项正整数数量与总件数。遇到同一件号的多配置、重名或子装配将拒绝合并。图纸明细表本体仍需原生重开核验。S07 在有许可的工作站执行，保留原生文件、重开记录、真实配合求解与 BOM 表证据。

## English

From the skill root, run the two commands above with a Python environment containing Open CASCADE. The saved STEP assembly must contain six aligned hole pairs, twelve pin fits and two sleeve fits. Check the measured diametral gap of 0.2 mm, axis error and axial overlap. The test covers actual cylindrical faces in static, upright, single-level assemblies. Native motion mates require SOLIDWORKS.

Add --native-json and --design-bom for two corresponding records from the same revision. This comparator checks file identities and quantities, rejects empty or ambiguous configurations and reports a separate native drawing-table requirement. Fixture-based tests cover the parser only.

## 密度与单位复算 / Theoretical mass

运行 [mass_basis.py](../scripts/mass_basis.py) 时使用任务 JSON、零件 STEP 目录和同版 BOM。脚本读取实体体积，核对密度、单位、逐件质量、数量和总重。每份任务和 BOM 的输入密度必须与 [参考记录](../assets/density-basis.json) 一致。教学计算采用名义钢材密度 7850 kg/m³，参考 [ArcelorMittal 钢材理论质量计算说明](https://orangebook.arcelormittal.com/explanatory-notes/cold-formed-sections/dimensions-of-sections)。此依据只用于说明钢材质量估算的假设。实际件的材料牌号、检验记录和供方数据待核。

~~~powershell
& $py -B scripts/mass_basis.py out/fit-B/job.json out/fit-B/result/三维模型 out/fit-B/result/BOM/BOM.json
~~~

The teaching cases use a nominal steel density of 7850 kg/m³. Multiply the volume in mm³ by the density in kg/m³ and divide by 1,000,000,000 to obtain kg. The checker independently reopens part STEP files and reconciles their mass and counts with the BOM. The cited assumption covers the exercise only. Production material certification is pending.
