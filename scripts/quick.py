"""Small-model dispatcher. Every result is a fresh project with a measured report."""
import argparse,subprocess,sys
from pathlib import Path
from model import load,write,normalize,need
from sw import fresh
from series import expand

HERE=Path(__file__).resolve().parent
DATA=HERE.parent/"assets"


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("task",choices=["flange-A","flange-B","sleeve","plate","pusher","frame","profile","fixture","servo","conveyor","sizing"])
    cli.add_argument("out",type=Path)
    cli.add_argument("--drawings",choices=["off","dxf","cad"],default="off")
    cli.add_argument("--excel",action="store_true")
    cli.add_argument("--native",action="store_true")
    args=cli.parse_args()
    out=fresh(args.out)
    print(out,flush=True)
    def invoke(name,*values):
        subprocess.run([sys.executable,"-B",str(HERE/name),*map(str,values)],check=True)
    if args.task=="sizing":
        need(not args.native and not args.excel and args.drawings=="off","计算书输出为 Markdown 和 JSON")
        invoke("sizing.py",DATA/"sizing.json",out/"calculation")
        return
    if args.task in ("pusher","frame","profile","fixture","servo","conveyor"):
        need(not args.native,"非标模板仅提供中性实体及配套图，原生特征须另行设计")
        config=[DATA/"automation.json"] if args.task=="pusher" else [DATA/"automation-library.json","--template",args.task]
        invoke("industrial.py",*config,out/"result","--drawings",args.drawings,*(["--excel"] if args.excel else []))
        return
    job=expand(DATA/"family.json")[args.task[-1]] if args.task.startswith("flange-") else load(DATA/(args.task+".json"))
    normalize(job)
    spec=out/"job.json"
    write(spec,job)
    need(args.drawings!="dxf","普通样例请选 cad 同出 DWG/DXF/PDF，或选 off 仅做交换体")
    invoke("sw.py","build",spec,"-o",out/"result","--mode","both" if args.native else "neutral",
            "--drawings","required" if args.drawings=="cad" else "off",*(["--excel"] if args.excel else []))


if __name__=="__main__":main()
