# 一句话建模 / One-request modeling

令 $s 为本技能目录，$py 为已装 OCP 的 Python 3.12。优先使用受信任项目根目录的 .solidworks-runtime\Scripts\python.exe。用 sw.py doctor 确认。工作区有两份技能时应将 autocad-skill 与 solidworks-skill 并列。完整任务例见 [参数](geometry.md)。

| 用户语句 / Task | 固定入口 / Action | 量测结果 / Check |
|---|---|---|
| 4 mm 隔环、销伸出 2，其他用教学值 | flange-A | 总长 44，销长 40，10 件 |
| 6 mm 隔环、销伸出 2，其他用教学值 | flange-B | 总长 46，销长 42，10 件 |
| 八孔法兰和带肩套 | sleeve | 2 体、总长 23、直径间隙 0.2 |
| 机架、槽型框架、推料机、伺服、夹具、输送段 | frame、profile、pusher、servo、fixture、conveyor | report.json 中核对装配数、检查位置、体积和待核项 |
| 电机、气缸、轴承等初筛 | sizing | calculation/选型计算书.md 和 summary.json |

```powershell
$env:PYTHONUTF8='1'
& $py -B "$s\scripts\quick.py" flange-B '.\flangeB' --excel
& $py -B "$s\scripts\quick.py" pusher '.\push' --drawings cad --excel
& $py -B "$s\scripts\quick.py" fixture '.\fixture' --drawings dxf --excel
& $py -B "$s\scripts\quick.py" sizing '.\size'
```

**判断路线**　默认 --drawings off 只生成中性模型和验证，--drawings cad 启用 AutoCAD 全流程。六种非标模板还支持 --drawings dxf。调用 --excel 还需要 Codex 随附的电子表格运行库。原生主程序可用且目标为 FL 系列等标准化任务时，给 quick.py 加 --native。非标模板仅输出交换体与二维工程图。

**修改参数**　只在用户选择教学示例时复用相应参数。个性化项目让 Agent 复制 assets/automation.json 与 sizing.json 到工作区，改尺寸后使用 industrial.py；方管、槽型、夹具、伺服和输送段改 automation-library.json 的 common 及对应模板。软件有内置接口边界，若输入超出，先读具体错误并更新设计与验证规则。出图后查看 result/report.json、BOM/BOM.json 和实际成品。

**English.** Pick a preset only for a matching demo. For a new design, translate dimensions and loads to a separate job file. Model units are millimetres. The actuator and slide representations are envelopes. Read the model back, check the actual occurrence count and inspect the HOLD list. Only the desktop branch may issue native SOLIDWORKS documents.
