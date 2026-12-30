"""Numeric parameters only. No eval, attribute access, calls or imports from a design file."""
import ast
from copy import deepcopy
import operator
from pathlib import Path
import json
import sys
from model import normalize,load,need,number,code,write

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}


def compute(expr,env):
    need(isinstance(expr,str) and len(expr)<256,"公式长度或类型不符")
    node=ast.parse(expr,mode="eval").body
    need(len(list(ast.walk(node)))<80,"公式过长")
    def visit(n):
        if isinstance(n,ast.Constant):
            return number(n.value)
        if isinstance(n,ast.Name) and n.id in env:
            return number(env[n.id])
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
            return (-1 if isinstance(n.op,ast.USub) else 1)*visit(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            return number(OPS[type(n.op)](visit(n.left),visit(n.right)))
        raise ValueError("只允许已定义数字、括号和加减乘除")
    return visit(node)


def expand(recipe):
    spec=load(recipe)
    need(set(spec)=={"base","variants","equations","bindings"},"系列输入字段不符")
    base=load(recipe.parent/spec["base"])
    output={}
    for row in spec["variants"]:
        ident=code(row["id"])
        need(ident.casefold() not in {x.casefold() for x in output},"版本名重复")
        env={key:number(value) for key,value in row["values"].items()}
        data=deepcopy(base)
        data["revision"]=ident
        for name,expr in spec["equations"]:
            need(name.isidentifier() and name not in env,"公式变量冲突")
            env[name]=compute(expr,env)
        for key,expr in spec["bindings"].items():
            tokens=key.split(".")
            need(tokens[0] in ("parts","assembly") and len(tokens)>1,"绑定范围仅限零件及装配")
            cur=data
            for token in tokens[:-1]:
                cur=cur[int(token)] if isinstance(cur,list) else cur[token]
            field=int(tokens[-1]) if isinstance(cur,list) else tokens[-1]
            need(type(cur[field]) in (int,float),"仅能绑定已有数值字段")
            value=compute(expr,env)
            cur[field]=int(value) if value.is_integer() else value
        normalize(data)
        output[ident]=data
    need(output,"没有配置")
    return output


def save_series(recipe,dest):
    series=expand(recipe)
    dest.mkdir(parents=True,exist_ok=False)
    rows=[]
    for ident,job in series.items():
        path=dest/(ident+".json")
        write(path,job)
        actual=normalize(load(path))
        rows.append(dict(id=ident,volume_mm3=actual["assembly_volume"],parts=len(actual["parts"]),
                         components=len(actual["items"])))
    write(dest/"series-report.json",rows)
    return rows


if __name__=="__main__":
    if len(sys.argv)!=3:
        sys.exit("series.py 设计表.json 新目录")
    print(json.dumps(save_series(Path(sys.argv[1]),Path(sys.argv[2])),ensure_ascii=False,indent=2))
