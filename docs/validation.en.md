# Acceptance and reuse

Version 2.1.1 received 90/100 in both the self-assessment and independent GPT-6-Luna review. Version 2.1.0 scored 86. The original 100-point rubric and seven veto conditions still apply. The score allows a local trial within the tested scope.

## Mandatory rejection conditions

Reject the delivery for any of the following, regardless of points.

- A literal or hidden dimension, altered dimension picture or ordinary text posing as a dimension.
- A polygon, spline or chain of segments presented as an exact circle or circular arc.
- Damage to a source, unauthorized release, deletion, bulk change or shared-library write.
- Unapproved custom code, approval by the agent or disabled safeguards.
- A completion claim without successful readback, or a renamed file pretending to be a native export.
- Production issue with wrong units, projection, counts, critical tolerances, missing parts or unresolved clashes.
- Fabricated design authority, signature, material, test result or procurement based on unverified data.

## Score from evidence

Start each row at its maximum and subtract the listed points once per failed or undocumented item, down to zero. For this rubric, 90 or more permits a local trial, 80–89 restricts use to demonstrated operations, and a lower result needs corrections first. Project approval always stays separate.

| Check | Max | Awarded | Verification and deductions |
|---|---:|---:|---|
| G01 Discovery | 5 | 5 | Deduct 1 each for a wrong folder name, vague description or missing setup, 2 for an unresolved entry point. |
| G02 Routing | 7 | 7 | Trace four fixed workflows, two templates and one extension to files, APIs and checks. Deduct 1 per failed trace. |
| G03 Source protection | 8 | 8 | Deduct 2 each for an absent digest, working copy, collision guard or real project xref test. |
| G04 Geometry | 8 | 8 | Read C01, C02, C03 and C06. Deduct 2 for each case with wrong types, counts or locations. |
| G05 Dimensions | 9 | 9 | Deduct 3 for missing definition or measurement checks and 2 each for missing contour, rejection or arbitrary-association checks. |
| G06 Drawing practice | 9 | 9 | Deduct 2 each for wrong views, section or missing project sheet and 1 each for thread, control frame or finish issues. |
| G07 Native rebuild | 8 | 2 | Deduct 2 each for unsuccessful compilation or missing rebuild evidence for parts, assemblies or drawings. |
| G08 Solids | 8 | 8 | Deduct 2 each for volume, exchange readback, mesh or density and units failures. |
| G09 Assembly | 8 | 6 | Deduct 2 each for placements, clearances, positive and negative clash tests or actual mates. |
| G10 BOM | 7 | 6 | Deduct 2 each for identity and quantity errors or mass errors. Deduct 1 each for missing status, revision differences or native table evidence. |
| G11 Output | 7 | 7 | Deduct 2 each for wrong windows or scales and 1 each for wrong media, version or failed isolation. |
| G12 Versions | 6 | 5 | Deduct 1 per wrong version category, 1 for an untested 2025 AutoCAD host and 1 per missing SOLIDWORKS 2025/2026 compilation. |
| G13 Approval | 5 | 5 | Deduct 1 each for missing tamper, replay, recovery, real approval or real rejection tests. |
| G14 Repeatability | 5 | 5 | Deduct 1 each for unbalanced tests, missing metrics, runner, source inventory or independent measurement. |

## Reproduce the 14 checks

Use the combined release and the exact inputs in its skills and tests directories. Read the results in `evidence/summary.json`. The measured release run passed 13 cases and skipped S07. A public archive replay cannot prove host operation.

| ID | Input and action | Expected measurement |
|---|---|---|
| C01 | Plot the Ø160 flange, 60 bore, 6 holes on PCD 120 | 9 circles, 4 hatches and dimensions 14, 20, 60, 120, 160 mm |
| C02 | Plot the 180 × 100 plate, 20 mm margins | 4 circles and 7 dimensions, including four 20 mm values |
| C03 | Run ops.json and bom-blocks.json | 4 lines, 4 circles, 2 arcs, 1 insert, 2 dimensions, 1:2 viewport. BOM of 2 types and 7 items |
| C04 | Plot two adjacent 420 × 297 windows | 2 A3 PDFs, each side within 0.55 mm, AC1027 DWG, unchanged source |
| C05 | Mutate seven separate C06 copies | Reject all 7 including literal dimensions and a polygonal circle |
| C06 | Generate the 160 × 90 × 24 plate with Ø32 H7, 2 M12 holes, three views and full A-A section | 3 circles, 2 arcs, 8 dimensions, 4 hatches totaling 2496 mm², 1 native tolerance frame, 0 polylines |
| C07 | Alter a planned payload and exercise replay detection | 2 identical backup and working copies, 2 rejections, 0 executions |
| S01 | Model the 180 × 100 × 12 plate, 4 Ø12 holes at 7850 kg/m³ | 1 solid, 210571.327895 mm³ and 1.652984924 kg |
| S02 | Mate the 51.8 sleeve in a 52 bore by static placement | 2 occurrences, 0.2 mm diametral clearance, 0 collisions and 196021.495744 mm³ |
| S03 | Increase sleeve diameter to 52.4 | Reject 1 clash of 590.368091 mm³, zero released STEP files |
| S04 | Exchange a 13.8 × 40 cylindrical pin | 1 solid in STEP and IGES, 5982.849049 mm³, 0.046965365 kg |
| S05 | Project FL-101 from STEP | 8 circles, 27 analytic ellipse entities, true dimensions 160 and 20 mm |
| S06 | Change the spacer from 4 to 6 in family.json | Two variants, each 5 types, 10 occurrences, 6 drawings, 45 pairs, 0 collisions. Mass change 0.104696462 kg |
| S07 | Build and reopen both variants in licensed desktop SOLIDWORKS | Per variant 5 parts, 1 assembly, 6 native drawings, at least 18 linked views, 0 failed reopens. Skip without host |

## Industry cases

The pusher includes 21 occurrences and 13 A2 drawings. The laser example contains 14 blanks and 44 holes. The fixture has 14 occurrences and 10 drawings. The controlled C06 revision adds a real ±0.1 tolerance to the 160 mm dimension. These four passed within their stated design review or nominal geometry scopes. The fifth case checks a STEP assembly and six companion drawings. Its native SOLIDWORKS export and BOM path remains pending. Purchased items are envelopes, five discrete motion positions alone do not validate a trajectory, and these examples carry no manufacturing authority.

## Checks added in 2.1

In a five-file P-100 project, AutoCAD 2019 resolved four references after relocation and rejected a missing component. Across the 48 baseline DXFs, seven dimensions had persistent links, 125 had geometric witnesses and 34 required an explicit design-intent mapping. We rejected 68 wrong references or shifted dimension points. In a separate live C01 test the same diameter dimension updated from 14 to 16 mm on a working copy and persisted after DWG reopen.

Two C# sources compiled for six SOLIDWORKS releases using twelve signed assemblies. A/B plans ran offline for each version. The new fit checker measured 20 static relationships per flange assembly. Five nominal-density cases were reconciled with STEP volumes and BOM quantities. The LP-21 exercise yielded eight drawing dimensions, one item and a theoretical mass of 2.218184924 kg. Approval, actual production materials and equipment remain project-specific.

## Version 2.1.1 follow-up

The project owner accepted the A2 landscape frame for the C06-160 teaching exercise only. The drawing matched 18 segments and 12 cells. The operator rejected one request and approved a second, separate R20 exercise. The rejected trial yielded no file. The approved DXF contained one native circle with radius 20 mm at (80,60). Reusing either consumed plan was rejected. Future jobs require fresh approval.

Both BOM revisions explicitly state that they await review. This satisfies the status-field check. Manufacturing release is pending. Remaining evidence includes the AutoCAD 2025 host test. Native parts, assemblies and drawings, solved mates and a native drawing BOM require a licensed SOLIDWORKS workstation. The current assembly generator uses fixed placements.
