Attribute VB_Name = "CadReadOnly"
Option Explicit
' Review before importing into VBA. Operates on the selected copy, no save.
Public Sub main()
    Dim sw As SldWorks.SldWorks
    Dim model As SldWorks.ModelDoc2
    Dim feat As SldWorks.Feature
    Dim mass As SldWorks.MassProperty
    Dim n As Long
    Set sw = Application.SldWorks
    Set model = sw.ActiveDoc
    If model Is Nothing Then Err.Raise 5, , "Open a working copy"
    If model.GetType = 3 Then Err.Raise 5, , "Open a model"
    If model.SelectionManager.GetSelectedObjectCount2(-1) <> 0 Then Err.Raise 5, , "Clear selection first"
    Set feat = model.FirstFeature
    Do While Not feat Is Nothing
        Debug.Print feat.GetTypeName2, feat.Name
        n = n + 1
        Set feat = feat.GetNextFeature
    Loop
    Set mass = model.Extension.CreateMassProperty
    If mass Is Nothing Then Err.Raise 5, , "Cannot obtain mass properties"
    mass.UseSystemUnits = True
    Debug.Print "MODEL", model.GetPathName
    Debug.Print "CONFIG", model.ConfigurationManager.ActiveConfiguration.Name
    Debug.Print "FEATURE_TREE_ROWS", n
    Debug.Print "VOLUME_MM3", mass.Volume * 1000000000#
    Debug.Print "MASS_KG", mass.Mass
    Debug.Print "DENSITY_KG_M3", mass.Density
End Sub
