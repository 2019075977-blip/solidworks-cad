# SOLIDWORKS 接口库复验 / Interop compatibility checks

在 Windows x64 上用 [check_versions.py](../scripts/check_versions.py) 对不同年版的两份主互操作程序集逐对验签、编译并测量两套设计计划。宿主重建、原生 BOM、配合求解和工程图重开仍需有许可的 SOLIDWORKS 桌面环境。

## 在本机复跑

从技能根目录运行。优先使用对应安装目录下的 `api\redist` 中的 `SolidWorks.Interop.sldworks.dll` 和 `SolidWorks.Interop.swconst.dll`。若在独立测试机上编译，请使用经授权的对应年版接口库目录。需要 Windows PowerShell、.NET Framework 4.x x64 编译器和 Python 3.12。参见 [SOLIDWORKS 接口库说明](https://help.solidworks.com/2026/english/api/sldworksapiprogguide/Welcome.htm?id=541094fb8a3348bbb22d823b8bcac876)。

```powershell
$py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$ref25 = 'C:\SDK\SW2025\api\redist'
$ref26 = 'C:\SDK\SW2026\api\redist'
& $py -B scripts/check_versions.py --refs 2025 $ref25 --refs 2026 $ref26 --out new-interop.json
```

将目录换成已核准的真实路径。联合包用户将 `$py` 设为环境检查给出的解释器。每个 `--refs` 后跟唯一年版及目录，可以只查一年。输出须为全新 JSON 文件。

1. 将两个文件复制到独立临时目录，验证 Authenticode 状态、发布者、程序集名、强名称令牌、年版主号和两者的完整版本一致性。比对原件、暂存件与编译用文件的 SHA-256。
2. 用 x64 `csc.exe` 分别编译 [Native.cs](../scripts/Native.cs) 与 [SwApi.cs](../templates/SwApi.cs)。后者只编译。前者仅运行固定的 `validate` 入口，读取 [系列公式](../assets/family.json) 生成的 A、B 两个计划。
3. 比对 5 个零件的截面数与体积、10 个装配实例、总体积 A 为 659322.154634 mm³、B 为 672659.283590 mm³。日志最后一项应是 `VALIDATED_WITHOUT_COM`。
4. 任一文件校验、编译或计划检查失败时停止。核对签名信任链、厂商名称及版本，修复后指定新报告路径。旧输出和主机设置保持原样。

## 本次编译证据

| 年版 | 实际程序集版本 | 双源编译 | A、B 计划 |
|---|---|---|---|
| 2019 | 27.3.0.52 | 通过 | 通过 |
| 2022 | 30.5.0.49 | 通过 | 通过 |
| 2023 | 31.5.0.52 | 通过 | 通过 |
| 2024 | 32.1.0.123 | 通过 | 通过 |
| 2025 | 33.0.0.5050 | 通过 | 通过 |
| 2026 | 34.1.0.140 | 通过 | 通过 |

联合包的 `evidence/interop21.json` 收录源文件、编译器和接口库摘要、签名状态、编译结果及各零件计划。编译产物摘要对应此次运行，后续构建会因编译器及时间戳而变化。复验应核对源文件和引用指纹、实际程序集版本及数值判据。跨年混配、将 33.x 冒作 2026、无效签名和重名输出四个负例均被拦截。

2019、2022 至 2024 复用本机验证目录，2025、2026 采用下列第三方 NuGet 包中 `lib/net48` 下的两份引用。各文件的 Windows Authenticode 状态均为 `Valid`，签名主体为 `Dassault Systemes SolidWorks Corp.`。包版本号与实际程序集号分别记录。发布包仅提供脚本与测量记录。

| NuGet 元数据 | 本次下载包 SHA-256 |
|---|---|
| [Visiativ.SOLIDWORKS.Interop 33.0.0](https://www.nuget.org/packages/Visiativ.SOLIDWORKS.Interop/33.0.0) | `34061E119765A391780E5A1BE3F18EFE571D1A63914CBC477270CA9AC7F5BAB2` |
| [Visiativ.SOLIDWORKS.Interop 34.0.0](https://www.nuget.org/packages/Visiativ.SOLIDWORKS.Interop/34.0.0) | `AE77BE5A9BE17948CE5D9E1F82708B9D840D39D21F07D987E4C84A5C22193454` |

## English

Run the PowerShell example from the skill root with your trusted Python interpreter and local reference paths. Use one `--refs YEAR DIRECTORY` per year and a new report filename. Each directory must contain the two matching, vendor-signed `sldworks` and `swconst` assemblies. Prefer your authorized SOLIDWORKS installation's `api\redist` directory. The checker uses Windows PowerShell and the x64 .NET Framework compiler. It operates on local files and performs no package installation.

The checker validates Authenticode, publisher, assembly identities, public key tokens, exact version pairing and copy digests. It compiles both C# sources, runs only the bundled runner's offline validation branch and compares the numeric plans for A and B. Both plans require five part definitions and ten occurrences, with totals of 659322.154634 and 672659.283590 mm³. Expect `COMPILED_AND_VALIDATED_WITHOUT_COM` for each version. Compare source and reference hashes and the results in `evidence/interop21.json` in the joint archive.

The table lists the actual assembly versions. The 2025 and 2026 tests used two signed DLLs from `lib/net48` in the third-party packages linked above. Their package identifiers differ from their assembly version numbers. Native rebuilding, real mates, drawing opening, BOM insertion and host-specific export require separate licensed workstation tests.
