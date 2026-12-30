# SOLIDWORKS coverage and verification

L1 is a built-in workflow for the specified subset. L2 points to an adaptation template. L3 requires reviewed task-specific code and an independent verifier. P0, P1 and P2 describe priority. Only the test reports establish execution. The SOLIDWORKS desktop path and AutoCAD 2025 require host validation.

| ID | Domain | API or command | Route | File | Verification | Priority |
|---|---|---|---|---|---|---|
| S01 | Read, open and rebuild | ISldWorks.OpenDoc6 / ActivateDoc3 / IModelDoc2.ForceRebuild3 | L1 | Native.cs, native.py | Verify paths, configuration, warnings and original hash | P0 |
| S02 | Templates, units and saving | ISldWorks.GetDocumentTemplate / NewDocument / IModelDocExtension.SaveAs | L1 | Native.cs | Check SI conversion, save result and reopened references | P0 |
| S03 | Sketch plane and profile | IFeature.Select2 / ISketchManager.InsertSketch / CreateCornerRectangle / CreateCircleByRadius | L1 | Native.cs | Check plane orientation, sketch state and body bounds | P0 |
| S04 | 2D and 3D sketches | ISketchManager.CreateLine / CreateArc / CreateSpline / CreateEllipse / Insert3DSketch | L3 | api_runner.py, SwApi.cs | Count segments and test closed contours | P1 |
| S05 | Sketch relations | ISketchRelationManager.AddRelation / IModelDoc2.SketchAddConstraints / FullyDefineSketch | L1/L3 | Native.cs, api_runner.py | Check constraint status, conflicts and remaining degrees of freedom | P0 |
| S06 | Driving dimensions | IModelDoc2.AddDimension2 / AddHorizontalDimension2 / IDimension.SetSystemValue3 | L3 | api_runner.py, SwApi.cs | Compare SI values and resulting geometry after a change | P0 |
| S07 | Sketch editing and blocks | ISketchManager.SketchTrim / SketchOffset2 / CreateLinearSketchStepAndRepeat / MakeSketchBlockFromSelected | L3 | api_runner.py, ComExport.py | Check profiles, pattern spacing and instance count | P1 |
| S08 | Reference geometry and curves | IFeatureManager.InsertRefPlane / IModelDoc2.InsertCoordinateSystem / InsertCompositeCurve | L3 | api_runner.py, SwApi.cs | Check plane normal, distances and endpoints | P1 |
| S09 | Boss extrusion and through holes | FeatureExtrusion3 / BRepPrimAPI_MakeCylinder / BRepAlgoAPI_Cut | L1 | Native.cs, solids.py | Check connected solid, net volume and bore axes | P0 |
| S10 | Thin features and cuts | IFeatureManager.FeatureCut4 / FeatureExtrusionThin2 | L3 | api_runner.py, SwApi.cs | Check termination, wall thickness and cut scope | P1 |
| S11 | Revolves and revolved cuts | IFeatureManager.FeatureRevolve2 / FeatureRevolveCut2 | L1/L3 | model.py, Native.cs, api_runner.py | Check coaxial segments. Native revolve requires a separate feature | P0 |
| S12 | Sweep and loft | CreateDefinition(swFmSweep) / ISweepFeatureData / InsertProtrusionBlend2 | L3 | api_runner.py, SwApi.cs | Verify profile order and guide intersections | P1 |
| S13 | Fillet, chamfer, shell and draft | IFeatureManager.InsertFeatureChamfer / IModelDoc2.FeatureFillet3 / InsertFeatureShell / IFeatureManager.InsertMultiFaceDraft | L3 | api_runner.py, SwApi.cs | Inspect edge set, local radii, walls and face count | P1 |
| S14 | Ribs and wraps | IFeatureManager.InsertRib / InsertWrapFeature | L3 | api_runner.py, SwApi.cs | Check direction, mid-plane and thickness | P1 |
| S15 | Hole Wizard and threads | IFeatureManager.HoleWizard5 / CreateDefinition(swFmCosmeticThread / swFmSweepThread) | L3 | api_runner.py, SwApi.cs | Check specification, depth, modeled versus cosmetic, and library | P0 |
| S16 | Linear and circular patterns | FeatureLinearPattern5 / FeatureCircularPattern5 / model.instances | L1/L3 | model.py, api_runner.py | Check seed inclusion, spacing and skipped instances | P0 |
| S17 | Mirror, scale and deform | IFeatureManager.InsertMirrorFeature2 / InsertScale / InsertFlexFeature | L3 | api_runner.py, SwApi.cs | Check symmetry plane, extents and merge state | P1 |
| S18 | Multibody split and booleans | IPartDoc.GetBodies2 / IBody2.Operations2 / BRepAlgoAPI_Fuse / Common | L1/L3 | solids.py, api_runner.py | Check volume balance, connected bodies and intersections | P1 |
| S19 | Surface modeling | IModelDoc2.InsertPlanarRefSurface / InsertOffsetSurface / InsertLoftRefSurface2 / IFeatureManager.InsertSweepSurface3 | L3 | api_runner.py, SwApi.cs | Check area, loops, continuity and tangency | P1 |
| S20 | Surface repair, knit and thicken | IFeatureManager.InsertSewRefSurface / IModelDoc2.InsertExtendSurface / FeatureBossThicken2 | L3 | api_runner.py, SwApi.cs | Measure open edges, gaps, normals and solid volume | P1 |
| S21 | Sheet metal and flat patterns | InsertSheetMetalBaseFlange2 / InsertSheetMetalHem2 / IModelDoc2.SetBendState / IPartDoc.ExportToDWG2 | L1/L3 | Native.cs, flat_check.py, laser.py | Check thickness, K, bend lines and extents. Native branch compiled | P1 |
| S22 | Weldments and cut lists | InsertWeldmentFeature / InsertStructuralWeldment4 / IBodyFolder.UpdateCutList | L1/L3 | industrial.py, shop_draw.py, api_runner.py | Verify section, trimmed length and quantity | P1 |
| S23 | Assembly insertion and placement | IAssemblyDoc.AddComponents3 / FixComponent / IComponent2.Transform2 | L1 | Native.cs, solids.py | Compare occurrence identity, transform and fixed status | P0 |
| S24 | Mates and degrees of freedom | IAssemblyDoc.AddMate5 / CreateMateData / CreateMate | L3 | api_runner.py, SwApi.cs | Test limits and allowed motion in the native host | P0 |
| S25 | Interference and clearance | IAssemblyDoc.InterferenceDetectionManager / GetInterferences / Common | L1 | fit_readback.py, Native.cs, model.py, solids.py | Check overlap, nominal diametral clearance and axial engagement | P0 |
| S26 | Exploded views | IAssemblyDoc.CreateExplodedView / ShowExploded2 / GetExplodedViewNames2 | L1/L3 | viewer.py, raster.js, api_runner.py | Verify display offsets and return to original coordinates | P1 |
| S27 | Replacement and Pack and Go | IAssemblyDoc.ReplaceComponents2 / IModelDocExtension.GetPackAndGo / SavePackAndGo | L3 | api_runner.py, ComExport.py | Reopen references and compare configuration and mates | P1 |
| S28 | Projection and orthographic views | IDrawingDoc.Create1stAngleViews2 / Create3rdAngleViews2 / IView.GetOutline | L1 | Native.cs, sheets.py | Check sheet, scale, projection and model references | P0 |
| S29 | Sections, details and auxiliary views | IDrawingDoc.CreateSectionViewAt5 / CreateDetailViewAt4 / CreateAuxiliaryViewAt2 | L1/L3 | sheets.py, api_runner.py | Verify cutting direction and local scale | P0 |
| S30 | Dimensions and model annotations | InsertModelAnnotations3 / IDisplayDimension.GetOverride / IDimension.SystemValue | L1 | Native.cs, sw_probe.py | Check for dangling dimensions, overrides and inconsistent values | P0 |
| S31 | Geometric tolerances and surface symbols | IModelDoc2.InsertGtol / IView.GetGTols / IModelDocExtension.InsertSurfaceFinishSymbol3 | L3 | api_runner.py, SwApi.cs | Inspect datum order, position and leader direction | P0 |
| S32 | BOM, balloons and hole tables | IView.InsertBomTable4 / InsertHoleTable3 / IBomTableAnnotation | L1/L3 | fit_readback.py, bom.py, bom_excel.py, Native.cs | Check STEP occurrences, drawing row IDs, mass and version delta | P0 |
| S33 | Materials, mass and center of gravity | IPartDoc.SetMaterialPropertyName2 / GetMaterialPropertyName2 / CreateMassProperty / IBody2.GetMassProperties | L1/L2/L3 | solids.py, sw_probe.py, ReadOnly.bas | Verify density basis, volume units and library assignment | P0 |
| S34 | Properties and title blocks | ICustomPropertyManager.Add3 / Get6 / ISheet.SetProperties2 | L1/L3 | Native.cs, api_runner.py | Check links, revision and configuration | P1 |
| S35 | Variants and design tables | IConfigurationManager.AddConfiguration2 / ShowConfiguration2 / IDesignTable.EditTable2 | L1/L3 | series.py, Native.cs, api_runner.py | Rebuild A and B. Embedded tables need native verification | P0 |
| S36 | Equations and parameters | IEquationMgr.Add3 / EvaluateAll / IDimension.SetSystemValue3 | L1/L3 | series.py, api_runner.py | Test dependent dimensions without evaluating arbitrary code | P0 |
| S37 | STEP, IGES and STL | IModelDocExtension.SaveAs / STEPCAFControl_Writer / IGESControl_Writer / StlAPI_Writer | L1 | Native.cs, solids.py | Check solids, volume, hierarchy, mesh closure and error | P0 |
| S38 | DWG, DXF, PDF and multi-sheet export | IDrawingDoc.ActivateSheet / SaveAs / swDxfMultiSheetOption | L1 | Native.cs, native.py, book.py | Check each sheet, dimension objects, scale and text | P0 |
| S39 | Imported geometry | IPartDoc.ImportDiagnosis / ISldWorks.LoadFile4 / STEPCAFControl_Reader | L1/L3 | sw.py, api_runner.py | Compare coordinates and geometry after transfer | P1 |
| S40 | Simulation | ISldWorks.GetAddInObject / ICWStudyManager.GetStudy / ICWStudy.RunAnalysis | L3 | api_runner.py, SwApi.cs | Check material, loads, restraints, convergence and solver status | P2 |
| S41 | Motion | IModelDocExtension.GetMotionStudyManager / IMotionStudyManager.GetMotionStudy / IMotionStudy.Calculate | L3 | api_runner.py, SwApi.cs | Check time steps, drives, trajectories and dynamic contact | P2 |
| S42 | PDM and workflows | IEdmVault5.LoginAuto / GetFileFromPath / IEdmFile5.LockFile / UnlockFile | L3 | api_runner.py, SwApi.cs | Check vault access, lock owner, state and approvals | P2 |
| S43 | Toolbox | ISldWorks.ImportToolboxItem / IComponent2.ReferencedConfiguration | L3 | api_runner.py, ComExport.py | Check library, designation and component configuration | P2 |
| S44 | Electrical and routing | ISldWorks.GetAddInObject / SOLIDWORKS Routing / Electrical API | L3 | api_runner.py, SwApi.cs | Verify add-in license, routing and connectivity | P2 |
| S45 | Display and mesh previews | IModelDoc2.ShowNamedView2 / ViewZoomtofit2 / STL 网格 | L1/L3 | viewer.py, raster.js | Compare rendered assembly, isolated part and exploded states | P1 |
| S46 | COM, VBA, C# and events | ISldWorks.RunMacro2 / COM / VBA / C# / ISwAddin.ConnectToSW | L1/L2/L3 | check_versions.py, sw.py, api_runner.py, ReadOnly.bas, SwApi.cs | Check version, session isolation, approval and saved result | P0 |
