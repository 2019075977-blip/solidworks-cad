# SOLIDWORKS modeling and drawing workflows

[中文](README.md) · [English](README.en.md) · [v2.1.1](CHANGELOG.md) · [ZIP](https://github.com/2019075977-blip/solidworks-cad/releases/download/v2.1.1/solidworks-skill.zip) · [完整双技能包 / Both skills](https://github.com/2019075977-blip/solidworks-cad/releases/download/v2.1.1/CAD-SW-Skills-v2.1.1.zip)

**Version 2.1.1 scored 90/100**, up from 86 on the same rubric. GPT-6-Luna independently tested the release. No veto condition was triggered. [Assessment](docs/validation.en.md) · [Independent JSON](docs/evidence/luna-final-211.json) · [Scorecard](docs/scorecard.xlsx)

[Six-version checks](references/interop-check.md) · [Fits and mass](references/fits.md) · [LP-21 STEP](examples/LP-21-01.step) · [Excel](examples/LP-21-BOM.xlsx)

Generate parameterized parts, static assemblies and drawings. The supplied pusher has 10 part definitions, 21 occurrences, 13 A2 sheets and five discrete position checks. Actuators and rails are simplified envelopes.

![气缸推料装配与拆分 / Pusher assembly and exploded view](docs/pusher.png)

## Quick start

Download the skill ZIP or clone the repository to the directory named `solidworks-skill`. Use Windows and Python 3.12 x64. Place both skills in sibling folders when using the integrated workflow. In a fresh PowerShell session run the following.

```powershell
$folder = Join-Path $HOME '.agents\skills\solidworks-skill'
git clone https://github.com/2019075977-blip/solidworks-cad.git $folder
Set-Location $folder
python -m venv .venv
$py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $py -m pip install --only-binary=:all: -r requirements.txt
& $py -B scripts/sw.py doctor
```

For a ZIP install, change to the extracted skill folder and start with the `python -m venv .venv` line. Run the next commands in that PowerShell session. If you open a new one, restore `$py` with the Resolve-Path line above. For the joint package, use the interpreter shown by doctor.

Ask your agent in a new session.

> Use $solidworks-skill to build the teaching pusher and export STEP, individual DXFs, the U-cover blank, an Excel BOM, pneumatic sizing and clearance evidence.

Or run this from the cloned folder.

```powershell
& $py -B scripts/quick.py flange-B out/flange --excel
```

- Run `quick.py flange-A` or `flange-B` for the parameterized pin-and-flange example. Use `sw.py build` for new part specifications and `sw.py inspect` to read back STEP or IGES.
- Run `& $py -B scripts/quick.py pusher out/pusher --drawings cad --excel` for the equipment review project. Pair this skill with autocad-skill. Select dxf for offline projections or cad for DWG, DXF and PDF.
- Run `& $py -B scripts/quick.py sizing out/calcs` for preliminary cylinder, clamp, motor, servo, bearing, guide, screw and belt calculations. Use matched supplier ratings to finalize the design.
- Open the offline preview to rotate the mesh and inspect the exploded assembly. Model files use mm. CSV and JSON retain the validated occurrence list.

[STEP assembly](examples/P-100.step) · [13-sheet PDF](examples/P-100.pdf) · [Excel BOM](examples/P-100-BOM.xlsx) · [Flange example](examples/FL-100.step)

Excel export requires the Node runtime bundled with Codex and @oai/artifact-tool. Technical examples use Chinese annotations. Verify fonts, view direction, allowable tolerances, approved materials and drawings before release.

## What has been tested

The CAD and neutral-model routes were executed. Native runners compiled against 2019 and 2022–2026 SOLIDWORKS interfaces. Desktop rebuilds, native BOM insertion, sheet metal export and Simulation need a licensed workstation. The joint test suite recorded 13 passes and 1 skip. Four of five industry scenarios met their stated review criteria. The native cross-application scenario is partial. These examples are for engineering review. Unconfirmed inputs keep production release on hold.

Approval is required before running any newly generated API code. The review dialog is single-use and runs with the operator's permissions. Read back the actual state before any retry.

[Full English tutorial](docs/tutorial.en.md) · [Coverage and verification](references/functions.en.md) · [Bilingual release notes](CHANGELOG.md) · [Companion skill](https://github.com/2019075977-blip/autocad-plot)

## Verify this release

Read the [project frame check](docs/evidence/c06-accepted.json) and [operator trial record](docs/evidence/operator-trial.json). The accepted frame applies only to the C06-160 teaching sheet. Each new API job requires a separate review.

The final run passed 62 unit tests. Strict readback checked 166 dimensions across 48 bundled DXF files. Six equipment templates produced 43 drawing sheets and two flat-pattern files. [Detailed results](docs/final-review.json)

[Rubric and 14 measured tasks](docs/validation.en.md) · [Paired run evidence](docs/verification.json) · [Chinese scoring sheet](docs/rubric.zh.md)

The joint public archive includes source, DXF, STEP, STL, PDF, Excel and audit records. The last-saved-by field was cleared or replaced in DXF files. Original DWG and IGES samples containing workstation metadata stay local. In the combined public archive, use `& $py -B tests/industry.py --exchange-only` for a limited replay. Cases requiring the omitted DWG files are marked partial. On a licensed AutoCAD workstation run `& $py -B tests/run_acceptance.py fresh-test --autocad` to rebuild and read back the outputs.
