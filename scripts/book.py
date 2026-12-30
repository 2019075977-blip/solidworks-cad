"""Combine one or more completed project folders into a bookmarked vector drawing set."""
from pathlib import Path
import importlib.util
import argparse
import os
import sys
import subprocess

sys.dont_write_bytecode=True
from model import need,load,code


def pages(folders):
    for folder in folders:
        if (folder/"job.json").is_file():
            job=load(folder/"job.json")
        else:
            source=load(folder/"source.json")
            job={"parts":[{"id":source["id"],"name":source["title"]}]}
        report=load(folder/"report.json")
        need(not report.get("errors"), f"{folder} 含失败项，检查后再汇编")
        titles={x["id"]:x["name"] for x in job["parts"]}
        if job.get("assembly"):
            titles[job["project"]]=job["title"]
        need(report.get("sheets") and set(report["sheets"])==set(titles), f"{folder} 工程图清单不完整")
        for ident,page in report["sheets"].items():
            code(ident)
            path=folder/"二维工程图"/ident/(ident+".pdf")
            need(path.is_file(),f"找不到图纸 {path}")
            yield path,ident+"  "+titles[ident],page["page_mm"]


def create_book(folders,out):
    from pypdf import PdfReader,PdfWriter
    need(out.suffix.lower()==".pdf" and not out.exists(),"需新建 PDF 文件，请使用未占用的文件名")
    sources=list(pages(folders))
    need(len({str(p.resolve()) for p,n,mm in sources})==len(sources),"请勿重复传入同一项目")
    writer=PdfWriter()
    for pos,(path,title,mm) in enumerate(sources):
        pdf=PdfReader(path)
        need(len(pdf.pages)==1 and not pdf.is_encrypted,f"{title} 页数或加密状态异常")
        sheet=pdf.pages[0]
        size=[float(v)*25.4/72 for v in (sheet.mediabox.width,sheet.mediabox.height)]
        if sheet.rotation%180:
            size.reverse()
        need(all(abs(a-b)<.1 for a,b in zip(size,mm)),f"{title} 纸张尺寸与校核报告不符")
        writer.add_page(sheet)
        writer.add_outline_item(title,pos)
    writer.add_metadata({"/Title":out.stem,"/Subject":"机械工程图","/Creator":"solidworks-skill"})
    writer.page_mode="/UseOutlines"
    from io import BytesIO
    stream=BytesIO()
    writer.write(stream)
    stream.seek(0)
    check=PdfReader(stream)
    need(len(check.pages)==len(sources) and [o.title for o in check.outline]==[s[1] for s in sources],
         "汇编页数或书签校核失败")
    for i,ref in enumerate(check.outline):
        need(check.get_destination_page_number(ref)==i,"书签跳转不正确")
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("xb") as f:
        f.write(stream.getvalue())
    return len(sources)


def main():
    parser=argparse.ArgumentParser(description="按项目参数顺序合并出图 PDF 并写入图号和图名书签")
    parser.add_argument("folders",type=Path,nargs="+")
    parser.add_argument("-o","--out",required=True,type=Path)
    args=parser.parse_args()
    if not importlib.util.find_spec("pypdf"):
        exe=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
        need(exe.is_file() and not os.getenv("_SW_BOOK_PYTHON"),"本功能需要安装 pypdf 的 Python 环境")
        return subprocess.run([str(exe),"-B",str(Path(__file__).resolve()),*sys.argv[1:]],
                              env={**os.environ,"PYTHONUTF8":"1","_SW_BOOK_PYTHON":"1"}).returncode
    n=create_book(args.folders,args.out)
    print(f"{args.out.resolve()}　共 {n} 张，已核对页数和书签")
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,KeyError,TypeError,OSError,ImportError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(1)
