# Engineering workflows and verification

Install the two skills in sibling folders named `autocad-skill` and `solidworks-skill`. Open the folder of the skill you want to run. Use Windows x64 and a trusted Python 3.12 installation. In a new project, create a virtual environment and install the pinned packages. The complete suite includes a Windows launcher. It can check the local environment, install the skills and start fixed examples.

## Choose an interpreter

For a standalone checkout, open PowerShell at the root of each skill and run this setup once in a new folder. If you installed the joint release, set `$py` to the interpreter path shown by the launcher or doctor instead. Keep the variable in the same PowerShell session.

```powershell
python -m venv .venv
$py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $py -m pip install --only-binary=:all: -r requirements.txt
$env:PYTHONUTF8 = '1'
```

Run the section for your product from its own folder. When switching products, select its interpreter again. Use a fresh output path each time. If a numbered suffix is added, follow the printed output path in every inspection command. Remove `--excel` for CSV and JSON on machines without the Codex spreadsheet runtime.

## AutoCAD commands

```powershell
$env:PYTHONUTF8 = '1'
& $py -B scripts/quick.py plate out/plate --id PL-150 --width 150 --height 90 --thickness 12 --hole 10 --edge 15 --material Aluminum
& $py -B scripts/quick.py flange out/flange --id FL-160 --outer 160 --bore 60 --thickness 20 --pcd 120 --hole 14 --count 6
& $py -B scripts/gb_plate.py make test.dxf
& $py -B scripts/gb_plate.py verify test.dxf
& $py -B scripts/dxf_ops.py make assets/bom-blocks.json items.dxf
& $py -B scripts/cad_bom.py items.dxf out/bom --block ITEM --excel
& $py -B scripts/laser.py nest assets/laser.json out/nest
& $py -B scripts/laser.py unfold assets/cover.json out/flat
& $py -B scripts/fit.py 32 H7/g6
```

The plate uses four symmetric through holes. Edge means the distance to the hole center. The command generates full-size geometry in millimetres and sizes the A3 sheet for the part. The six-hole flange uses a 120 mm pitch circle. Both jobs use real dimensions and reopen the saved DWG in another process. Inspect the PDF and the JSON report. The C06 exercise uses first-angle views, a full section, two threaded holes, a geometric tolerance frame and a surface texture block. The matching retrofit command can add a real symmetric tolerance and process notes to a copy of that particular drawing.

The DXF-only tools use ezdxf. DWG and PDF generation require a licensed full AutoCAD installation, Core Console, an appropriate metric template, a matching CTB or STB and PDF plotter, plus Poppler. Simplified Chinese AutoCAD 2019 was tested. Templates compiled for AutoCAD 2025 require validation inside that host. The starter drawings use Chinese text and simfang.ttf. Check local fonts, media names, line weights and plot styles before issue.

For a drawing inventory use `& $py -B scripts/cad.py inspect file.dwg -o out/scan`. Batch conversion reads the first level of a folder. Use `& $py -B scripts/cad.py batch source -o out/set`. Default processing uses configured metric layouts or saved model-space windows. Use explicit sheets in the JSON for multiple windows or scales. The fit option is for previews only. Model dimensions must always measure the geometry.

To practice offline, start with the two `gb_plate.py` commands. Expect 3 circles, 2 arcs, 8 dimensions, 4 hatches and a geometric tolerance frame. The block example should yield 2 item types and 7 units. With AutoCAD installed, run `& $py -B scripts/cad.py inspect test.dxf --strict-dimensions -o out/audit`. Read `verified_layout_dimensions` in `inspect.json`. Direct dimensions in model space and paper layouts are checked against their complete labels, including prefixes, suffixes and symmetric tolerance values. Nested block dimensions, split text, limit dimensions and unequal deviations require dedicated review.

## SOLIDWORKS and neutral models

```powershell
& $py -B scripts/sw.py doctor
& $py -B scripts/quick.py flange-B out/flange-guide --excel
& $py -B scripts/quick.py pusher out/pusher --drawings dxf --excel
& $py -B scripts/quick.py fixture out/jig --drawings cad --excel
& $py -B scripts/quick.py sizing out/sizing
& $py -B scripts/sw.py build assets/acceptance-set.json --mode neutral --drawings off -o out/full
& $py -B scripts/sw.py inspect out/full/三维模型/FL-100.step
& $py -B scripts/sw.py build assets/acceptance-set.json --mode native --only-native -o out/native
& $py -B scripts/sw.py export source/part.sldprt --flat -o out/sheet
```

Use the supplied parameters only for a demo. Copy the JSON to a separate project for custom parts. A plate uses [length, width, thickness] and holes [x, y, diameter] relative to the plate center. A turned part uses [diameter, incremental length] segments. The origin is the center of the starting XY face. Assembly coordinates are absolute and rotations are about Z. A radial pattern follows the named part's off-center holes. All model input lengths are in mm. The native API converts to metres.

`flange-A` and `flange-B` generate two variants. The spacer grows from 4 to 6 mm, the pin from 40 to 42 mm and total height from 44 to 46 mm. There are 5 part definitions and 10 occurrences. With a given density of 7850 kg/m³ the mass increases by approximately 0.10469646 kg. The STEP reader compares occurrence names, positions, orientation and volume with the design input. STL is checked separately for volume error and edge pairing. IGES transfer may lose assembly structure.

The six equipment examples are frame, profile, pusher, fixture, servo and conveyor. Use the `pusher` template with the paired AutoCAD skill for the U-cover blank. The `dxf` route uses geometric projections, the `cad` route adds native DWG and PDF using AutoCAD. Industrial examples are review models. Actuator and guide envelopes require supplier CAD and a verified mounting design. Pusher, fixture and servo each use five sample positions. The other three templates use one static placement each. A continuous path, control logic and dynamics require a separate study.

The sizing report covers cylinders, clamps, motors, servos, bearings, linear guides, ball screws and timing belts. The example assumptions, pricing and catalog limits require project-specific verification. The output carries model quantities and reference masses, including hardware envelopes. The BOM is a design review list. Procurement requires an approved materials list and independent checks.

For the pusher, open `out/pusher/result/report.json` and reconcile `BOM/BOM.xlsx` with the STEP occurrences. Expect 10 part numbers, 21 occurrences and 13 drawing sheets. Check all 210 component pairs at each of 0, 40, 80, 120 and 160 mm. The cut and bend DXFs are separate files. Use `--drawings cad` in a fresh output directory to add DWG and PDF. With a licensed SOLIDWORKS host, export verification calls the paired AutoCAD skill's strict inspection command. Host validation is pending.

## Native and offline boundaries

SOLIDWORKS desktop, its matching interop assemblies, .NET Framework compiler, metric templates and a local license are required for native files. The C# runner was compile-tested against interop versions for 2019 and 2022–2026. Native part, assembly, drawing, sheet metal and BOM workflows require a desktop acceptance run. Supplying an approved .sldbomtbt template requests an inserted native table. The automated three-view drawing requires review of tolerances, annotations, section and table placement. The SW export route also uses the companion AutoCAD reader to verify exported drawings.

Excel export uses the packaged Codex Node runtime with @oai/artifact-tool. Set CAD_ARTIFACT_NODE to its trusted node directory if necessary. The source CSV, JSON and the checked XLSX serve different readers. Quantities and masses must be checked after editing the design. Missing densities keep totals pending.

## Custom API policy

Use `& $py -B scripts/api_runner.py plan templates/request.json new-folder` to prepare a review. Inspect the input copies, purpose, complete code, side effects and output assertions. `& $py -B scripts/api_runner.py review new-folder` requires a real person to click the approval window. The approval expires and is single-use. Run `& $py -B scripts/api_runner.py status new-folder` to check the current state after errors. The approval mechanism runs with the caller's permissions. Untrusted code requires an independently secured environment. No automated approval or replay is permitted. Source replacement, deletion, bulk edits and external changes require explicit authorization.

The current automatic checks cover the stated geometry and sample inputs. Shop approval requires customer templates, materials, tolerances, a controlled BOM, actual supplier parts, DFM, safety assessment and engineering sign-off. A failed or skipped check always remains visible.


## Version 2.1 checks

[Signed interop builds](../references/interop-check.md) · [Cylindrical faces and BOM](../references/fits.md)


## Independent LP-21 trial

Use the following command to rebuild the 200 × 120 × 12 mm test plate with four 12 mm through holes. At the given 7850 kg/m³ density, the expected mass is 2.218184924 kg. The bill of materials lists one review item.

~~~powershell
& $py -B scripts/sw.py build examples/LP-21.json --mode neutral --drawings off --excel -o out/lp21
~~~


## v2.1.1

Compare the [scorecard](scorecard.xlsx) with the [measured scope](validation.en.md). The C06-160 approval covers the A2 teaching layout only. The [two decisions](evidence/operator-trial.json) apply to separate test requests. Use the joint launcher to start a new human review trial. A close or timeout grants no consent.
