// Compile against the installed SOLIDWORKS interop assemblies using .NET Framework x64.
// No SOLIDWORKS installation, proprietary templates or DLLs are shipped here.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
using SwView=SolidWorks.Interop.sldworks.View;

public class Segment {
    public double diameter, length, offset;
}
public class Piece {
    public string id, name, material, color, scale, type;
    public double? density_kg_m3;
    public double width, height, length, volume;
    public double[][] cuts;
    public Segment[] profiles;
}
public class Instance {
    public string tag, part;
    public double[] xyz;
    public double angle;
}
public class Templates { public string part, assembly, drawing; }
public class AssemblySettings { public string scale; }
public class Request {
    public int schema;
    public string project, title, projection, revision, units;
    public bool demo;
    public Piece[] parts;
    public Instance[] items;
    public AssemblySettings assembly;
    public Templates templates;
    public string source, configuration, bom_template;
    public bool make_drawing, only_native, auto_dimension, iges, flat;
}

public sealed class Native {
    const int Part=(int)swDocumentTypes_e.swDocPART;
    const int Asm=(int)swDocumentTypes_e.swDocASSEMBLY;
    const int Drw=(int)swDocumentTypes_e.swDocDRAWING;
    const int A3=(int)swDwgPaperSizes_e.swDwgPaperA3size;
    readonly JavaScriptSerializer json=new JavaScriptSerializer { MaxJsonLength=64*1024*1024 };
    readonly List<string> events=new List<string>();
    readonly List<string> warnings=new List<string>();
    readonly List<string> written=new List<string>();
    readonly List<Action> restore=new List<Action>();
    readonly Dictionary<string,string> paths=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    ISldWorks sw;
    Request job;
    string output;
    string originalDirectory;
    bool owns, restored=true;
    int pdfPages;
    string failure;
    static void Check(bool ok,string msg) { if(!ok) throw new InvalidOperationException(msg); }
    void Log(string s) { events.Add(s); Console.WriteLine(s); }
    void Warn(string s) { warnings.Add(s); Log("WARN "+s); }
    static double M(double value) { return value/1000.0; }
    static string Full(string s) { return Path.GetFullPath(s); }
    static bool Same(string a,string b) {
        return !String.IsNullOrEmpty(a) && !String.IsNullOrEmpty(b)
            && Full(a).Equals(Full(b),StringComparison.OrdinalIgnoreCase);
    }
    static string Id(string s) {
        Check(!String.IsNullOrWhiteSpace(s) && s.IndexOfAny(Path.GetInvalidFileNameChars())<0 &&
              s.Trim(' ','.')==s && s.Length<=130,"Invalid file identifier");
        return s;
    }
    static double[] Matrix(Instance item) {
        double a=item.angle*Math.PI/180.0,c=Math.Cos(a),s=Math.Sin(a);
        return new double[] {c,s,0,-s,c,0,0,0,1,M(item.xyz[0]),M(item.xyz[1]),M(item.xyz[2]),1,0,0,0};
    }
    static double[] Scale(string text) {
        string[] terms=(text??"1:1").Split(':');
        Check(terms.Length==2,"Invalid scale");
        double[] n=terms.Select(t=>Double.Parse(t,CultureInfo.InvariantCulture)).ToArray();
        Check(n[0]>0 && n[1]>0,"Nonpositive scale");
        return n;
    }
    static int Kind(string path) {
        switch(Path.GetExtension(path).ToLowerInvariant()) {
            case ".sldprt":return Part;
            case ".sldasm":return Asm;
            case ".slddrw":return Drw;
            default:throw new InvalidOperationException("Unsupported native document");
        }
    }
    void Validate() {
        Check(job.schema==1 && job.units=="mm","Expected schema 1, mm");
        Check(job.projection=="first" || job.projection=="third","Unknown projection");
        if(!String.IsNullOrEmpty(job.source)) {
            int kind=Kind(job.source);
            Check(File.Exists(job.source),"Source file missing");
            if(kind==Drw) Check(String.IsNullOrEmpty(job.configuration),"A drawing has no part configuration");
            return;
        }
        Check(job.parts!=null && job.parts.Length>0 && job.items!=null,"No parts");
        var ids=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(Piece p in job.parts) {
            Check(ids.Add(Id(p.id)),"Duplicate ID");
            Check(p.width>0 && p.height>0 && p.length>0 && p.volume>0,"Nonpositive dimensions");
            Scale(p.scale);
            double volume=0,z=0;
            foreach(Segment sec in p.profiles) {
                Check(Math.Abs(sec.offset-z)<1e-6 && sec.length>0,"Invalid axial offset");
                double a=sec.diameter>0?Math.PI*sec.diameter*sec.diameter/4:p.width*p.height;
                foreach(double[] hole in p.cuts) {
                    Check(hole.Length==3 && hole[2]>0,"Invalid through hole");
                    a-=Math.PI*hole[2]*hole[2]/4;
                }
                Check(a>0,"Invalid cross section");
                z+=sec.length;
                volume+=a*sec.length;
            }
            Check(Math.Abs(z-p.length)<1e-6 && Math.Abs(volume-p.volume)<Math.Max(.00001,p.volume*1e-9),
                  "Volume disagreement "+p.id);
            Log("PLAN "+p.id+" profiles="+p.profiles.Length+" volume_mm3="+volume.ToString("F4",CultureInfo.InvariantCulture));
        }
        if(job.items.Length>0) {
            Check(!ids.Contains(Id(job.project)) && job.assembly!=null,"Invalid assembly ID");
            Scale(job.assembly.scale);
            foreach(Instance i in job.items) {
                Check(ids.Contains(i.part) && i.xyz.Length==3,"Bad assembly component");
                double[] tr=Matrix(i);
                Check(Math.Abs(tr[0]*tr[4]-tr[1]*tr[3]-1)<1e-9,"Transform is not rigid");
            }
            Log("PLAN components="+job.items.Length);
        }
    }
    void Pref(swUserPreferenceIntegerValue_e key,int value) {
        int k=(int)key,old=sw.GetUserPreferenceIntegerValue(k);
        if(old==value)return;
        restore.Add(delegate {
            sw.SetUserPreferenceIntegerValue(k,old);
            Check(sw.GetUserPreferenceIntegerValue(k)==old,"Could not restore "+key);
        });
        sw.SetUserPreferenceIntegerValue(k,value);
        Check(sw.GetUserPreferenceIntegerValue(k)==value,"Unable to set "+key);
    }
    void Pref(swUserPreferenceToggle_e key,bool value) {
        int k=(int)key;
        bool old=sw.GetUserPreferenceToggle(k);
        if(old==value)return;
        restore.Add(delegate {
            sw.SetUserPreferenceToggle(k,old);
            Check(sw.GetUserPreferenceToggle(k)==old,"Could not restore "+key);
        });
        sw.SetUserPreferenceToggle(k,value);
        Check(sw.GetUserPreferenceToggle(k)==value,"Unable to set "+key);
    }
    void Connect() {
        var before=new HashSet<int>(Process.GetProcessesByName("SLDWORKS").Select(p=>p.Id));
        Type prog=Type.GetTypeFromProgID("SldWorks.Application",true);
        sw=(ISldWorks)Activator.CreateInstance(prog);
        int pid=sw.GetProcessID();
        Check(pid>0 && !before.Contains(pid) && sw.GetDocumentCount()==0,
              "No isolated SOLIDWORKS session was available. Existing session left untouched.");
        owns=true;
        sw.Visible=false;
        sw.UserControl=false;
        originalDirectory=sw.GetCurrentWorkingDirectory();
        Log("SOLIDWORKS "+sw.RevisionNumber()+" PID "+pid);
    }
    void Finish() {
        if(!owns)return;
        for(int i=restore.Count-1;i>=0;--i) {
            try {restore[i]();} catch(Exception e) { restored=false;Warn(e.Message); }
        }
        try {
            if(!String.IsNullOrEmpty(originalDirectory))sw.SetCurrentWorkingDirectory(originalDirectory);
        } catch(Exception e) {restored=false;Warn(e.Message);}
        try {
            if(!sw.Visible)sw.ExitApp();
            else Warn("Session became visible. Left it open for the operator.");
        } catch(Exception e) {Warn("ExitApp: "+e.Message);}
    }
    string Template(int type) {
        Templates tmp=job.templates??new Templates();
        string t=type==Part?tmp.part:(type==Asm?tmp.assembly:tmp.drawing);
        if(String.IsNullOrEmpty(t))
            t=sw.GetDocumentTemplate(type,"",type==Drw?A3:0,0,0);
        if(!File.Exists(t)) {
            int key=(int)(type==Part?swUserPreferenceStringValue_e.swDefaultTemplatePart:
                     (type==Asm?swUserPreferenceStringValue_e.swDefaultTemplateAssembly:
                                swUserPreferenceStringValue_e.swDefaultTemplateDrawing));
            string explicitInput=type==Part?tmp.part:(type==Asm?tmp.assembly:tmp.drawing);
            Check(String.IsNullOrEmpty(explicitInput),"Requested template not found: "+explicitInput);
            t=sw.GetUserPreferenceStringValue(key);
        }
        Check(File.Exists(t),"No template for document type "+type+". Check SOLIDWORKS default templates.");
        string ext=type==Part?".prtdot":type==Asm?".asmdot":".drwdot";
        Check(t.EndsWith(ext,StringComparison.OrdinalIgnoreCase),"Wrong template type: "+t);
        Log("Using "+t);
        return t;
    }
    ModelDoc2 New(int type) {
        var d=(ModelDoc2)sw.NewDocument(Template(type),type==Drw?A3:0,0,0);
        Check(d!=null,"NewDocument failed");
        return d;
    }
    void Activate(ModelDoc2 d) {
        string path=d.GetPathName();
        if(!String.IsNullOrEmpty(path)) {
            int err=0;
            var active=(ModelDoc2)sw.ActivateDoc3(Path.GetFileName(path),false,
                                 (int)swRebuildOnActivation_e.swDontRebuildActiveDoc,ref err);
            Check(active!=null && err==0 && Same(path,active.GetPathName()),"Activation failed "+path+" code "+err);
        }
        var cur=(ModelDoc2)sw.ActiveDoc;
        Check(cur!=null && (String.IsNullOrEmpty(path)?cur.GetTitle()==d.GetTitle():Same(path,cur.GetPathName())),
              "Refusing to save the wrong active document");
        d.ClearSelection2(true);
    }
    void Rebuild(ModelDoc2 d) {
        Activate(d);
        Check(d.ForceRebuild3(false),"Rebuild failed for "+d.GetTitle());
        d.ClearSelection2(true);
    }
    void Property(ModelDoc2 d,string key,string value) {
        if(String.IsNullOrWhiteSpace(value))return;
        CustomPropertyManager p=d.Extension.get_CustomPropertyManager("");
        int code=p.Add3(key,(int)swCustomInfoType_e.swCustomInfoText,value,
                        (int)swCustomPropertyAddOption_e.swCustomPropertyReplaceValue);
        if(code!=0)Warn("Property "+key+" not written, code "+code);
    }
    void SetIdentity(ModelDoc2 d,string id,string title,string material) {
        Property(d,"DrawingNo",id);Property(d,"Description",title);
        Property(d,"Revision",job.revision);Property(d,"MaterialNote",material);
        Property(d,"图号",id);Property(d,"名称",title);
        if(job.demo)Property(d,"Status","演示图，未经审签");
    }
    string Save(ModelDoc2 d,string leaf,bool nativeFile) {
        Activate(d);
        string target=Path.Combine(output,Id(leaf));
        Check(!File.Exists(target),"Output already exists "+leaf);
        int opt=(int)swSaveAsOptions_e.swSaveAsOptions_Silent;
        if(!nativeFile)opt|=(int)swSaveAsOptions_e.swSaveAsOptions_Copy;
        int err=0,warn=0;
        bool saved=d.Extension.SaveAs(target,(int)swSaveAsVersion_e.swSaveAsCurrentVersion,opt,null,ref err,ref warn);
        Check(saved && err==0 && File.Exists(target) && new FileInfo(target).Length>0,
              "SaveAs failed "+leaf+" code "+err+" "+(swFileSaveError_e)err);
        if(warn!=0)Warn(leaf+" "+(swFileSaveWarning_e)warn);
        if(nativeFile)Check(Same(d.GetPathName(),target),"Saved document path mismatch");
        written.Add(leaf);
        Log("SAVED "+leaf);
        return target;
    }
    void FlatPattern(ModelDoc2 doc,string id) {
        Activate(doc);
        var part=(PartDoc)doc;
        object[] bodies=part.GetBodies2((int)swBodyType_e.swSolidBody,false) as object[];
        Check(bodies!=null && bodies.Length==1 && ((Body2)bodies[0]).IsSheetMetal(),
            "Flat export requires a single sheet-metal body");
        string path=doc.GetPathName();
        foreach(int option in new int[]{1,5}) {
            string leaf=id+(option==1?"-CUT.dxf":"-BEND-REFERENCE.dxf");
            string full=Path.Combine(output,leaf);
            Check(!File.Exists(full),"Flat pattern output exists");
            doc.ClearSelection2(true);
            bool ok=part.ExportToDWG2(full,path,(int)swExportToDWG_e.swExportToDWG_ExportSheetMetal,
                true,null,false,false,option,null);
            Check(ok && File.Exists(full) && new FileInfo(full).Length>64,"Flat pattern export failed");
            written.Add(leaf);
            Log("SHEET_METAL mask="+option+" "+leaf);
        }
    }
    void ModelFormats(ModelDoc2 d,string id) {
        if(job.only_native)return;
        Save(d,id+".step",false);
        if(job.iges)Save(d,id+".igs",false);
        Pref(swUserPreferenceIntegerValue_e.swExportStlUnits,(int)swLengthUnit_e.swMM);
        Pref(swUserPreferenceToggle_e.swSTLBinaryFormat,true);
        Pref(swUserPreferenceToggle_e.swSTLComponentsIntoOneFile,true);
        Pref(swUserPreferenceToggle_e.swSTLDontTranslateToPositive,true);
        Pref(swUserPreferenceToggle_e.swSTLShowInfoOnSave,false);
        Save(d,id+".stl",false);
    }

    static Feature FirstPlane(ModelDoc2 doc) {
        Feature plane=(Feature)doc.FirstFeature();
        while(plane!=null && plane.GetTypeName2()!="RefPlane")plane=(Feature)plane.GetNextFeature();
        Check(plane!=null,"No reference plane in part template");
        return plane;
    }
    void Extrude(ModelDoc2 d,Piece p,Segment section,int index) {
        d.ClearSelection2(true);
        Check(FirstPlane(d).Select2(false,0),"Cannot select the first reference plane");
        var mgr=d.SketchManager;
        mgr.InsertSketch(true);
        var sketch=mgr.ActiveSketch;
        Check(sketch!=null && !sketch.Is3D(),"A planar sketch was not started");
        Feature feature=(Feature)(object)sketch;
        bool db=mgr.AddToDB;
        try {
            mgr.AddToDB=true;
            if(section.diameter>0) {
                Check(mgr.CreateCircleByRadius(0,0,0,M(section.diameter/2))!=null,"Outer profile failed");
            } else {
                double w=M(p.width)/2,h=M(p.height)/2;
                Check(mgr.CreateCornerRectangle(-w,-h,0,w,h,0)!=null,"Plate profile failed");
            }
            foreach(double[] hole in p.cuts)
                Check(mgr.CreateCircleByRadius(M(hole[0]),M(hole[1]),0,M(hole[2]/2))!=null,"Hole sketch failed");
        } finally {mgr.AddToDB=db;}
        d.ClearSelection2(true);
        if(job.auto_dimension) {
            int scheme=(int)swAutodimScheme_e.swAutodimSchemeBaseline;
            int relations=(int)(swSketchFullyDefineRelationType_e.swSketchFullyDefineRelationType_Coincident |
                                swSketchFullyDefineRelationType_e.swSketchFullyDefineRelationType_Horizontal |
                                swSketchFullyDefineRelationType_e.swSketchFullyDefineRelationType_Vertical |
                                swSketchFullyDefineRelationType_e.swSketchFullyDefineRelationType_Concentric);
            int status=mgr.FullyDefineSketch(true,true,relations,true,scheme,null,scheme,null,-1,-1);
            Log(p.id+" FullyDefineSketch result="+status);
        }
        int state=sketch.GetConstrainedStatus();
        Check(state!=(int)swConstrainedStatus_e.swOverConstrained &&
              state!=(int)swConstrainedStatus_e.swNoSolution && state!=(int)swConstrainedStatus_e.swInvalidSolution,
              p.id+" invalid sketch status "+state);
        if(state!=(int)swConstrainedStatus_e.swFullyConstrained)
            Warn(p.id+" sketch "+index+" is not confirmed fully constrained ("+(swConstrainedStatus_e)state+")");
        mgr.InsertSketch(true);
        Check(mgr.ActiveSketch==null,"Sketch editing did not finish");
        feature.Name="Profile_"+index;
        d.ClearSelection2(true);
        Check(feature.Select2(false,0),"Cannot select sketch for extrusion");
        int end=(int)swEndConditions_e.swEndCondBlind;
        int start=(int)(section.offset==0?swStartConditions_e.swStartSketchPlane:swStartConditions_e.swStartOffset);
        var boss=d.FeatureManager.FeatureExtrusion3(true,false,false,end,end,M(section.length),0,
            false,false,false,false,0,0,false,false,false,false,true,true,true,start,M(section.offset),false);
        Check(boss!=null,"Extrusion failed "+p.id+" #"+index);
        bool warning;
        int err=boss.GetErrorCode2(out warning);
        Check(err==0 || warning,"Extrusion error "+err);
        if(err!=0)Warn("Extrusion warning "+err);
        boss.Name="Extrusion_"+index;
        d.ClearSelection2(true);
    }
    static double Extreme(Body2 body,int axis,int sign) {
        double x,y,z;
        Check(body.GetExtremePoint(axis==0?sign:0,axis==1?sign:0,axis==2?sign:0,out x,out y,out z),
              "Extreme point query failed");
        return 1000.0*(axis==0?x:axis==1?y:z);
    }
    void VerifyPart(ModelDoc2 d,Piece p) {
        object[] bodies=(object[])((PartDoc)d).GetBodies2((int)swBodyType_e.swSolidBody,false);
        Check(bodies!=null && bodies.Length==1,p.id+" expected one solid");
        var body=(Body2)bodies[0];
        var mp=(double[])body.GetMassProperties(1.0);
        double v=mp[3]*1e9;
        Check(Math.Abs(v-p.volume)<=Math.Max(.001,p.volume*1e-6),p.id+" solid volume mismatch mm3="+v);
        double[] box={-p.width/2,-p.height/2,0,p.width/2,p.height/2,p.length};
        for(int i=0;i<6;i++)
            Check(Math.Abs(Extreme(body,i%3,i<3?-1:1)-box[i])<0.002,p.id+" bounding box or template plane mismatch");
        Log("SOLID "+p.id+" volume_mm3="+v);
        if(p.density_kg_m3.HasValue)
            Log("THEORETICAL_MASS_KG "+p.id+" "+(v*p.density_kg_m3.Value/1e9));
    }
    void MakePart(Piece p) {
        var d=New(Part);
        SetIdentity(d,p.id,p.name,p.material);
        int index=0;
        foreach(Segment sec in p.profiles)Extrude(d,p,sec,++index);
        double[] c={0,0,0,1.0,0.8,0.4,0.35,0,0};
        for(int i=0;i<3;i++)c[i]=Convert.ToInt32(p.color.Substring(1+i*2,2),16)/255.0;
        d.MaterialPropertyValues=c;
        Rebuild(d);
        VerifyPart(d,p);
        d.ShowNamedView2("",(int)swStandardViews_e.swIsometricView);
        d.ViewZoomtofit2();
        paths.Add(p.id,Save(d,p.id+".SLDPRT",true));
        ModelFormats(d,p.id);
    }
    void VerifyAssembly(AssemblyDoc a) {
        object[] list=(object[])a.GetComponents(true);
        Check(list!=null && list.Length==job.items.Length,"Component count mismatch");
        var expected=job.items.ToList();
        foreach(Component2 c in list) {
            Check(!c.IsSuppressed() && c.IsFixed(),"Component suppressed or not fixed "+c.Name2);
            var mat=(double[])c.Transform2.ArrayData;
            Instance found=expected.FirstOrDefault(x=>Same(paths[x.part],c.GetPathName()) &&
                Matrix(x).Take(13).Select((v,n)=>Math.Abs(v-mat[n])).Max()<1e-7);
            Check(found!=null,"Unexpected component transform "+c.Name2);
            expected.Remove(found);
        }
        Log("Verified fixed positions for "+list.Length+" components");
        InterferenceDetectionMgr mgr=a.InterferenceDetectionManager;
        Check(mgr!=null,"Interference manager unavailable");
        try {
            mgr.TreatCoincidenceAsInterference=false;
            object hits=mgr.GetInterferences();
            int count=mgr.GetInterferenceCount();
            Log("VOLUME_INTERFERENCES "+count);
            Check(count==0 && (hits==null || ((Array)hits).Length==0),"Interference detected or evaluation failed");
        } finally { mgr.Done(); }
    }
    void MakeAssembly() {
        var d=New(Asm);
        var a=(AssemblyDoc)d;
        SetIdentity(d,job.project,job.title,"");
        string[] names=job.items.Select(i=>paths[i.part]).ToArray();
        double[] transforms=job.items.SelectMany(i=>Matrix(i)).ToArray();
        object[] inserted=(object[])a.AddComponents3(names,transforms,job.items.Select(i=>"").ToArray());
        Check(inserted!=null && inserted.Length==names.Length,"AddComponents3 failed");
        foreach(Component2 c in inserted) {
            Check(c!=null,"Missing component after AddComponents3");
            d.ClearSelection2(true);
            if(!c.IsFixed()) {
                Check(c.Select4(false,null,false),"Component selection failed");
                a.FixComponent();
            }
        }
        Rebuild(d);
        VerifyAssembly(a);
        d.ShowNamedView2("",(int)swStandardViews_e.swIsometricView);
        d.ViewZoomtofit2();
        paths.Add(job.project,Save(d,job.project+".SLDASM",true));
        ModelFormats(d,job.project);
        Warn("Components are positioned and fixed. No kinematic mates have been inferred.");
    }
    void InspectViews(DrawingDoc drawing,bool generated) {
        Sheet page=(Sheet)drawing.GetCurrentSheet();
        double w=0,h=0;
        page.GetSize(ref w,ref h);
        Check(w>0 && h>0,"Invalid sheet size");
        var boxes=new List<double[]>();
        var first=(SwView)drawing.GetFirstView();
        var view=first==null?null:(SwView)first.GetNextView();
        int dims=0;
        while(view!=null) {
            var b=(double[])view.GetOutline();
            Check(b!=null && b.Length==4 && b[0]<b[2] && b[1]<b[3],"Invalid drawing view");
            Check(b[0]>=-0.0001 && b[1]>=-0.0001 && b[2]<=w+.0001 && b[3]<=h+.0001,
                  "View outside sheet: "+view.GetName2());
            if(generated)Check(view.ReferencedDocument!=null,"View without source: "+view.GetName2());
            foreach(double[] a in boxes)
                if(Math.Min(b[2],a[2])-Math.Max(b[0],a[0])>.001 && Math.Min(b[3],a[3])-Math.Max(b[1],a[1])>.001)
                    Warn(page.GetName()+" potentially overlapping view outlines");
            boxes.Add(b);
            dims+=view.GetDisplayDimensionCount();
            for(var dd=view.GetFirstDisplayDimension5();dd!=null;dd=dd.GetNext5()) {
                Check(!dd.GetOverride(),"Overridden dimension detected");
                var dimension=dd.GetDimension2(0);
                Check(dimension!=null,"Dangling or unreadable dimension");
                Log("DIM_SI "+dimension.FullName+"="+dimension.SystemValue);
            }
            Log("VIEW "+view.GetName2()+" scale="+view.ScaleDecimal+" source="+view.GetReferencedModelName());
            view=(SwView)view.GetNextView();
        }
        if(generated)Check(boxes.Count>=3,"Expected three projected views");
        if(dims==0)Warn(page.GetName()+" no displayed model dimensions");
        Log("SHEET "+page.GetName()+" size_mm="+(1000*w)+"x"+(1000*h)+" views="+boxes.Count+" dimensions="+dims);
    }
    void DrawingFormats(ModelDoc2 d,string id,bool generated) {
        var drawing=(DrawingDoc)d;
        string[] sheets=(string[])drawing.GetSheetNames();
        Check(sheets!=null && sheets.Length>0,"Drawing has no sheets");
        string active=((Sheet)drawing.GetCurrentSheet()).GetName();
        foreach(string sheet in sheets) {
            Check(drawing.ActivateSheet(sheet),"Cannot activate "+sheet);
            InspectViews(drawing,generated);
        }
        Check(drawing.ActivateSheet(active),"Cannot restore active sheet");
        if(generated)Save(d,id+".SLDDRW",true);
        if(job.only_native)return;
        // With ExportData=null SaveAs exports all sheets to PDF.
        Save(d,id+".pdf",false);
        pdfPages+=sheets.Length;
        Pref(swUserPreferenceIntegerValue_e.swDxfMultiSheetOption,(int)swDxfMultisheet_e.swDxfActiveSheetOnly);
        for(int i=0;i<sheets.Length;i++) {
            Check(drawing.ActivateSheet(sheets[i]),"Cannot activate sheet");
            string stem=sheets.Length==1?id:id+"-"+(i+1).ToString("D2");
            Log(stem+" -> "+sheets[i]);
            Save(d,stem+".dwg",false);
            Save(d,stem+".dxf",false);
        }
        drawing.ActivateSheet(active);
    }
    Dictionary<string,int> PartsList(AssemblyDoc assembly) {
        var rows=new Dictionary<string,int>(StringComparer.OrdinalIgnoreCase);
        object[] list=(object[])assembly.GetComponents(true);
        Check(list!=null,"No active top-level assembly components");
        foreach(Component2 component in list) {
            if(component.IsSuppressed() || component.ExcludeFromBOM)continue;
            string key=FileKey(component);
            rows[key]=rows.ContainsKey(key)?rows[key]+1:1;
        }
        Check(rows.Count>0,"No components included in BOM");
        return rows;
    }
    static string FileKey(Component2 c) {
        string path=c.GetPathName();
        Check(!String.IsNullOrWhiteSpace(path),"Virtual or unresolved component needs a persistent part number");
        return Path.GetFullPath(path)+"|"+c.ReferencedConfiguration;
    }
    void ExportTopLevel(ModelDoc2 d,string id) {
        var rows=PartsList((AssemblyDoc)d);
        var values=rows.OrderBy(k=>k.Key).Select(k=>new {
            part=Path.GetFileName(k.Key.Split('|')[0]),configuration=k.Key.Split('|')[1],quantity=k.Value
        }).ToArray();
        string file=Path.Combine(output,id+"-native-bom.json");
        Check(!File.Exists(file),"Would overwrite existing BOM");
        File.WriteAllText(file,json.Serialize(values),new UTF8Encoding(false));
        Check(json.DeserializeObject(File.ReadAllText(file))!=null,"BOM read failed");
        Log("NATIVE_BOM "+rows.Count+" groups "+rows.Values.Sum()+" components");
    }
    void CheckBom(DrawingDoc dr,bool insert) {
        var page=(SwView)dr.GetFirstView();
        Check(page!=null,"Missing drawing sheet");
        var front=(SwView)page.GetNextView();
        Check(front!=null && front.ReferencedDocument!=null,"Missing source for BOM");
        var expected=PartsList((AssemblyDoc)front.ReferencedDocument);
        string cfg=front.ReferencedConfiguration;
        if(insert) {
            Check(File.Exists(job.bom_template),"Expected an approved .sldbomtbt BOM template");
            double w=0,h=0;
            ((Sheet)dr.GetCurrentSheet()).GetSize(ref w,ref h);
            var inserted=front.InsertBomTable4(false,w-.012,h-.012,
                (int)swBOMConfigurationAnchorType_e.swBOMConfigurationAnchor_TopRight,
                (int)swBomType_e.swBomType_TopLevelOnly,cfg,job.bom_template,false,
                (int)swNumberingType_e.swNumberingType_None,false);
            Check(inserted!=null,"BOM insertion failed");
            Check(((ModelDoc2)dr).ForceRebuild3(false),"BOM rebuild failed");
        }
        var counts=new Dictionary<string,int>(StringComparer.OrdinalIgnoreCase);
        int tables=0;
        for(var owner=page;owner!=null;owner=(SwView)owner.GetNextView()) {
            for(var table=owner.GetFirstTableAnnotation();table!=null;table=table.GetNext()) {
                if(table.Type!=(int)swTableAnnotationType_e.swTableAnnotation_BillOfMaterials)continue;
                var bom=(BomTableAnnotation)(object)table;
                tables++;
                for(int n=0;n<table.RowCount;n++){
                    object[] arr=bom.GetComponents2(n,cfg) as object[];
                    if(arr==null)continue;
                    foreach(Component2 c in arr){
                        if(c==null)continue;
                        string key=FileKey(c);
                        counts[key]=counts.ContainsKey(key)?counts[key]+1:1;
                    }
                }
            }
        }
        Check(tables==1 && counts.Count==expected.Count &&
              expected.All(pair=>counts.ContainsKey(pair.Key) && counts[pair.Key]==pair.Value),
              "BOM configuration, row components or instance quantities differ");
        Log("BOM_TABLE_VERIFIED "+cfg+" group_count="+counts.Count+" quantity="+counts.Values.Sum());
    }
    void MakeDrawing(string id,string path,string title,string scale) {
        var d=New(Drw);
        var dr=(DrawingDoc)d;
        Check(dr.GetSheetCount()==1,"Choose a single-sheet drawing template without predefined views");
        var sheet=(Sheet)dr.GetCurrentSheet();
        double w=0,h=0;
        int paper=sheet.GetSize(ref w,ref h);
        var settings=(double[])sheet.GetProperties2();
        double[] factor=Scale(scale);
        bool first=job.projection=="first";
        sheet.SetProperties2(paper,(int)settings[1],factor[0],factor[1],first,w,h,settings[7]!=0);
        Check(first?dr.Create1stAngleViews2(path):dr.Create3rdAngleViews2(path),"Three-view creation failed");
        // Scale is allowed to follow the active drawing template. Record differences explicitly.
        Rebuild(d);
        var sheetState=(double[])sheet.GetProperties2();
        Check((sheetState[4]!=0)==first,"Sheet projection setting mismatch");
        if(Math.Abs(sheetState[2]/sheetState[3]-factor[0]/factor[1])>1e-7)
            Warn(id+" requested drawing scale "+scale+" differs from auto-fit sheet scale");
        SetIdentity(d,id,title,"");
        if(job.auto_dimension) {
            d.ClearSelection2(true);
            dr.InsertModelAnnotations3((int)swImportModelItemsSource_e.swImportModelItemsFromEntireModel,
                (int)swInsertAnnotation_e.swInsertDimensionsMarkedForDrawing,true,true,false,false);
            Rebuild(d);
        }
        if(Kind(path)==Asm) {
            if(!String.IsNullOrEmpty(job.bom_template))CheckBom(dr,true);
            else Warn(id+" no BOM template supplied. Separate native BOM JSON only.");
        }
        Warn(id+" native drawing is an orthographic draft. Check view scales, dimensions, sections, title block and approvals.");
        DrawingFormats(d,id,true);
    }

    void ExportSource() {
        string path=Full(job.source);
        string id=Id(Path.GetFileNameWithoutExtension(path));
        Check(sw.SetCurrentWorkingDirectory(Path.GetDirectoryName(path)),"Cannot set reference directory");
        int kind=Kind(path),err=0,warn=0;
        int options=(int)(swOpenDocOptions_e.swOpenDocOptions_ReadOnly|swOpenDocOptions_e.swOpenDocOptions_Silent);
        var doc=sw.OpenDoc6(path,kind,options,job.configuration??"",ref err,ref warn);
        Check(doc!=null && err==0 && Same(doc.GetPathName(),path),"OpenDoc6 failed or unresolved references: "+(swFileLoadError_e)err);
        if(warn!=0)Warn("OpenDoc6 "+(swFileLoadWarning_e)warn);
        int critical=(int)(swFileLoadWarning_e.swFileLoadWarning_ViewMissingReferencedConfig |
            swFileLoadWarning_e.swFileLoadWarning_ComponentMissingReferencedConfig |
            swFileLoadWarning_e.swFileLoadWarning_DimensionsReferencedIncorrectlyToModels);
        // Older interop libraries report missing components as load errors but
        // do not define the newer external-reference warning bit.
        swFileLoadWarning_e missingRefs;
        if(Enum.TryParse<swFileLoadWarning_e>("swFileLoadWarning_MissingExternalReferences",out missingRefs))
            critical|=(int)missingRefs;
        Check((warn&critical)==0,"Cannot export with missing references, configurations or dangling dimensions");
        Activate(doc);
        if(kind!=Drw) {
            if(!String.IsNullOrEmpty(job.configuration)) {
                Check(doc.ShowConfiguration2(job.configuration) &&
                    String.Equals(doc.ConfigurationManager.ActiveConfiguration.Name,job.configuration,StringComparison.OrdinalIgnoreCase),
                    "Requested configuration not active");
            }
            Log("Configuration "+doc.ConfigurationManager.ActiveConfiguration.Name);
            if(kind==Asm) {
                var a=(AssemblyDoc)doc;
                a.ResolveAllLightWeightComponents(false);
                object[] all=(object[])a.GetComponents(false);
                Check(all!=null && all.Length>0,"No assembly components");
                foreach(Component2 c in all)
                    Check(c.IsSuppressed() || c.GetModelDoc2()!=null,"Unresolved component "+c.Name2);
            }
        }
        Rebuild(doc);
        if(job.flat) {
            Check(kind==Part,"Use a single-body sheet metal part");
            FlatPattern(doc,id);
            return;
        }
        if(kind==Asm)ExportTopLevel(doc,id);
        if(kind==Drw)DrawingFormats(doc,id,false);
        else {
            ModelFormats(doc,id);
            if(job.make_drawing)MakeDrawing(id,path,id,"1:1");
        }
        // Never save changes back to the source, even if a rebuild dirtied it.
    }
    void ReadBack() {
        Connect();
        var docPaths=new List<string>();
        if(String.IsNullOrEmpty(job.source)) {
            foreach(Piece p in job.parts) paths.Add(p.id,Path.Combine(output,p.id+".SLDPRT"));
            if(job.items.Length>0)paths.Add(job.project,Path.Combine(output,job.project+".SLDASM"));
            docPaths.AddRange(paths.Values);
            foreach(string id in paths.Keys)docPaths.Add(Path.Combine(output,id+".SLDDRW"));
        } else if(job.make_drawing && Kind(job.source)!=Drw) {
            docPaths.Add(Path.Combine(output,Path.GetFileNameWithoutExtension(job.source)+".SLDDRW"));
        }
        foreach(string path in docPaths) {
            Check(File.Exists(path),"Missing saved native file "+path);
            int err=0,warn=0,kind=Kind(path);
            int flags=(int)(swOpenDocOptions_e.swOpenDocOptions_Silent|swOpenDocOptions_e.swOpenDocOptions_ReadOnly);
            var d=sw.OpenDoc6(path,kind,flags,"",ref err,ref warn);
            Check(d!=null && err==0 && Same(path,d.GetPathName()),"Could not reopen "+path+" code "+err);
            Check((warn & ~(int)swFileLoadWarning_e.swFileLoadWarning_ReadOnly)==0,"Unresolved reopen warning "+warn);
            Rebuild(d);
            if(kind==Part)VerifyPart(d,job.parts.First(x=>Same(paths[x.id],path)));
            if(kind==Asm)VerifyAssembly((AssemblyDoc)d);
            if(kind==Drw) {
                DrawingDoc dr=(DrawingDoc)d;
                foreach(string page in (string[])dr.GetSheetNames()) {
                    Check(dr.ActivateSheet(page),"Cannot select saved sheet");
                    InspectViews(dr,true);
                    if(!String.IsNullOrEmpty(job.bom_template) &&
                       (String.IsNullOrEmpty(job.source) ? job.items.Length>0 &&
                        Path.GetFileNameWithoutExtension(path)==job.project : Kind(job.source)==Asm))
                        CheckBom(dr,false);
                }
            } else {
                var mp=d.Extension.CreateMassProperty();
                Check(mp!=null,"Cannot read native mass properties");
                mp.UseSystemUnits=true;
                Check(mp.Volume>0,"Invalid volume after reopening");
                Log("MASS_PROPERTIES "+Path.GetFileName(path)+" volume_m3="+mp.Volume+
                    " mass_kg="+mp.Mass+" density="+mp.Density+" (check material assignment)");
            }
            Log("REOPENED "+Path.GetFileName(path));
        }
    }
    void Execute() {
        Connect();
        if(!String.IsNullOrEmpty(job.source)) { ExportSource();return; }
        foreach(Piece p in job.parts)MakePart(p);
        if(job.items.Length>0) {
            MakeAssembly();
            ExportTopLevel((ModelDoc2)sw.GetOpenDocumentByName(paths[job.project]),job.project);
        }
        var bad=new List<string>();
        foreach(Piece p in job.parts) {
            try {MakeDrawing(p.id,paths[p.id],p.name,p.scale);}
            catch(Exception e) {bad.Add(p.id+" "+e.Message);}
        }
        if(job.items.Length>0) {
            try {MakeDrawing(job.project,paths[job.project],job.title,job.assembly.scale??"1:1");}
            catch(Exception e) {bad.Add(job.project+" "+e.Message);}
        }
        Check(bad.Count==0,"Drawing errors: "+String.Join(" | ",bad));
    }
    int Run(string[] args) {
        bool validate=args.Length==2 && args[0]=="validate";
        bool audit=args.Length==3 && args[0]=="reopen";
        try {
            Check(validate || audit || (args.Length==3 && args[0]=="run"),"Use validate request.json or run/reopen request.json output");
            job=json.Deserialize<Request>(File.ReadAllText(args[1],Encoding.UTF8));
            Validate();
            if(validate) {Log("VALIDATED_WITHOUT_COM");return 0;}
            string folder=Full(args[2]);
            if(audit) {
                Check(File.Exists(Path.Combine(folder,"native-report.json")) && !File.Exists(Path.Combine(folder,"reopen.json")),"Invalid reopen folder");
                output=folder;
                ReadBack();
            } else {
                Check(!Directory.Exists(folder) && !File.Exists(folder),"Native output directory must be new");
                Directory.CreateDirectory(folder);
                output=folder;
                Execute();
            }
        } catch(Exception e) {
            failure=e.GetType().Name+" "+e.Message;
            Console.Error.WriteLine(failure);
        } finally {
            Finish();
            if(output!=null) {
                var report=new {success=(failure==null && restored),error=failure,options_restored=restored,
                               files=written.ToArray(),log=events.ToArray(),warnings=warnings.ToArray(),pdf_pages=pdfPages};
                File.WriteAllText(Path.Combine(output,audit?"reopen.json":"native-report.json"),json.Serialize(report),new UTF8Encoding(false));
            }
        }
        return failure==null && restored?0:1;
    }
    [STAThread]
    public static int Main(string[] args) {
        Console.OutputEncoding=new UTF8Encoding(false);
        System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
        return new Native().Run(args);
    }
}
