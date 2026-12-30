"""Export a read-back BOM using a locally installed Codex spreadsheet runtime."""
import argparse,sys,os,json,subprocess,shutil,tempfile
from pathlib import Path


def runtime():
    default=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/node"
    base=Path(os.environ.get("CAD_ARTIFACT_NODE",str(default))).resolve()
    exe=base/"bin"/("node.exe" if os.name=="nt" else "node")
    modules=base/"node_modules"
    if not exe.is_file() or not (modules/"@oai/artifact-tool").is_dir():
        raise FileNotFoundError("缺 Codex 随附的 Node 与 @oai/artifact-tool。保留 CSV，未生成 XLSX")
    return exe,modules


def export(source,dest,verify_png=None):
    source=Path(source).resolve(strict=True)
    dest=Path(dest).absolute()
    if dest.exists() or dest.suffix.lower()!=".xlsx":
        raise ValueError("必须指定新的 XLSX 文件名")
    exe,modules=runtime()
    payload=json.loads(source.read_text(encoding="utf-8-sig"))
    if not payload.get("rows"):
        raise ValueError("物料清单为空")
    with tempfile.TemporaryDirectory(prefix="cad-bom-") as folder:
        folder=Path(folder)
        entry=folder/"export.mjs"
        mod=folder/"node_modules"
        # Create a temporary module lookup link without changing the user's installs.
        if os.name=="nt":
            ps=Path(os.environ["WINDIR"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            subprocess.run([str(ps),"-NoProfile","-NonInteractive","-Command",
                "New-Item -ItemType Junction -Path $env:CAD_BOM_LINK -Target $env:CAD_BOM_MODULES -ErrorAction Stop | Out-Null"],
                env={**os.environ,"CAD_BOM_LINK":str(mod),"CAD_BOM_MODULES":str(modules)},check=True)
        else:
            mod.symlink_to(modules,target_is_directory=True)
        try:
            if mod.resolve()!=modules.resolve():
                raise ValueError("模块目录连接不符")
            shutil.copyfile(Path(__file__).with_name("bom_export.mjs"),entry)
            tmp=folder/"verified.xlsx"
            proc=subprocess.run([str(exe),str(entry),str(source),str(tmp)],cwd=folder,
                                 capture_output=True,timeout=180)
            if proc.returncode!=0 or not tmp.is_file():
                raise RuntimeError((proc.stderr+proc.stdout).decode("utf-8","replace")[-1200:])
            with dest.open("xb") as out:
                out.write(tmp.read_bytes())
            if tmp.read_bytes()!=dest.read_bytes():
                raise RuntimeError("XLSX 复制校验失败")
            if verify_png:
                with Path(verify_png).open("xb") as f:
                    f.write((folder/"render.png").read_bytes())
        finally:
            if mod.parent==folder and mod.exists() and mod.resolve()==modules.resolve():
                if os.name=="nt":
                    os.rmdir(mod)
                else:
                    mod.unlink()
    return str(dest)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("json",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--preview",type=Path)
    args=ap.parse_args()
    print(export(args.json,args.output,args.preview))
