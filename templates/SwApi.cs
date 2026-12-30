// Approved sw-csharp payload. One input, a standalone SLDPRT named part.SLDPRT.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class SwApi {
    static void Check(bool ok,string error){if(!ok)throw new InvalidOperationException(error);}
    [STAThread]
    public static int Main(){
        var pids=new HashSet<int>();
        foreach(var p in Process.GetProcessesByName("SLDWORKS"))pids.Add(p.Id);
        var app=(ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application",true));
        bool owns=false;
        try{
            Check(!pids.Contains(app.GetProcessID()) && app.GetDocumentCount()==0,"Need an isolated process");
            owns=true;
            app.Visible=false;
            string source=Path.Combine(System.Environment.GetEnvironmentVariable("CAD_WORK"),"part.SLDPRT");
            string target=Path.Combine(System.Environment.GetEnvironmentVariable("CAD_OUT"),"part.step");
            Check(File.Exists(source)&&!File.Exists(target),"Invalid input/output");
            int e=0,w=0;
            int flags=(int)(swOpenDocOptions_e.swOpenDocOptions_ReadOnly|swOpenDocOptions_e.swOpenDocOptions_Silent);
            var d=app.OpenDoc6(source,(int)swDocumentTypes_e.swDocPART,flags,"",ref e,ref w);
            Check(d!=null && e==0 && (w & ~2)==0,"OpenDoc6 failed");
            var active=app.ActivateDoc3(Path.GetFileName(source),false,1,ref e) as ModelDoc2;
            Check(active!=null && e==0 && String.Equals(source,active.GetPathName(),StringComparison.OrdinalIgnoreCase),"Wrong active document");
            Check(d.ForceRebuild3(false),"Rebuild failed");
            d.ClearSelection2(true);
            var mp=d.Extension.CreateMassProperty();
            mp.UseSystemUnits=true;
            Console.WriteLine("m3={0:G16} kg={1:G16}",mp.Volume,mp.Mass);
            bool ok=d.Extension.SaveAs(target,0,3,null,ref e,ref w);
            Check(ok && e==0 && w==0 && File.Exists(target),"SaveAs or conversion failed");
            return 0;
        }finally{if(owns&&!app.Visible)app.ExitApp();}
    }
}
