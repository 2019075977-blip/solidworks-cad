"""Compile both bundled C# sources against verified SOLIDWORKS PIAs, without COM."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import native
from model import need, normalize
from series import expand


ROOT = Path(__file__).resolve().parents[1]
MAJOR = {2019: 27, 2022: 30, 2023: 31, 2024: 32, 2025: 33, 2026: 34}
TOKENS = {
    "SolidWorks.Interop.sldworks.dll": "7c4797c3e4eeac03",
    "SolidWorks.Interop.swconst.dll": "19f43e188e4269d8",
}
TEMPLATE = ROOT / "templates/SwApi.cs"
RECIPE = ROOT / "assets/family.json"
EXPECTED_VOLUME = {"A": 659322.154634, "B": 672659.283590}

# Run only the fixed OS metadata check. No NuGet installation scripts or package tools.
READ_METADATA = r"""
$ErrorActionPreference = 'Stop'
$env:PSModulePath = "$PSHOME\Modules"
Import-Module "$PSHOME\Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1"
Import-Module "$PSHOME\Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1"
$rows = foreach ($file in 'SolidWorks.Interop.sldworks.dll','SolidWorks.Interop.swconst.dll') {
    $path = Join-Path -Path (Get-Location).Path -ChildPath $file
    $sig = Get-AuthenticodeSignature -LiteralPath $path
    if ($sig.Status -ne 'Valid') { throw "Invalid Authenticode signature: $file ($($sig.Status))" }
    $cert = $sig.SignerCertificate
    $publisher = $cert.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false)
    if ($publisher -ne 'Dassault Systemes SolidWorks Corp.') { throw "Unexpected publisher: $file" }
    $identity = [Reflection.AssemblyName]::GetAssemblyName($path)
    [pscustomobject]@{
        file = $file
        assembly = $identity.Name
        version = $identity.Version.ToString()
        token = [BitConverter]::ToString($identity.GetPublicKeyToken()).Replace('-','').ToLowerInvariant()
        authenticode = $sig.Status.ToString()
        publisher = $publisher
        signer_thumbprint = $cert.Thumbprint
    }
}
$rows | ConvertTo-Json -Compress
"""


def run_checked(args, cwd):
    proc = subprocess.run(args, cwd=cwd, capture_output=True, timeout=90)
    log = (proc.stdout + proc.stderr).decode("utf-8-sig", "replace")
    need(proc.returncode == 0, f"{Path(args[0]).name} 验证失败 {log[-1400:]}")
    return log


def verify_pair(source, staged, year):
    staged.mkdir()
    for name in TOKENS:
        original = source / name
        need(original.is_file() and not original.is_symlink(), f"需提供常规接口文件 {name}")
        shutil.copyfile(original, staged / name)
    shell = Path(os.environ["WINDIR"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    rows = json.loads(run_checked(
        [str(shell), "-NoProfile", "-NonInteractive", "-Command", READ_METADATA], staged))
    need({row["file"] for row in rows} == set(TOKENS), "缺少接口文件元数据")
    for row in rows:
        name = row["file"]
        need(row["assembly"] == Path(name).stem and row["token"] == TOKENS[name],
             f"{name} 程序集标识与预期不符")
        need(int(row["version"].split(".")[0]) == MAJOR[year],
             f"{year} 年版需要 {MAJOR[year]}.x，实际为 {row['version']}")
        row["sha256"] = native.checksum(staged / name)
        need(row["sha256"] == native.checksum(source / name), "接口库副本与原件不一致")
    need(len({row["version"] for row in rows}) == 1, "两个程序集版本不匹配")
    return rows


def validate_variant(exe, revision, data):
    plan = normalize(data)
    need(len(plan["parts"]) == 5 and len(plan["items"]) == 10, "A/B 计划数量不符")
    need(math.isclose(plan["assembly_volume"], EXPECTED_VOLUME[revision], abs_tol=1e-5, rel_tol=0),
         "A/B 计划体积与独立验收值不符")
    request = exe.parent / f"{revision}.json"
    request.write_text(json.dumps(plan, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    log = run_checked([str(exe), "validate", str(request)], exe.parent)
    lines = [line for line in log.splitlines() if line]
    need(lines[-2:] == ["PLAN components=10", "VALIDATED_WITHOUT_COM"] and len(lines) == 7,
         "未取得完整离线校验标记")
    for part, line in zip(plan["parts"], lines):
        expected = f"PLAN {part['id']} profiles={len(part['profiles'])} volume_mm3="
        need(line.startswith(expected) and math.isclose(
            float(line[len(expected):]), part["volume"], abs_tol=.000051, rel_tol=0),
            f"离线计划截面或体积不符 {part['id']}")
    return {"revision": revision, "volume_mm3": round(plan["assembly_volume"], 6), "log": lines}


def check_release(year, source):
    need(os.name == "nt", "需要 Windows Authenticode 及 .NET Framework x64 编译器")
    with tempfile.TemporaryDirectory(prefix="sw-pia-") as tmp:
        staged, build = Path(tmp) / "refs", Path(tmp) / "build"
        signatures = verify_pair(source.resolve(strict=True), staged, year)
        build.mkdir()
        env = native.detect(staged)
        runner = native.compile_runner(build, env)
        for row in signatures:
            need(native.checksum(build / row["file"]) == row["sha256"], "引用副本发生变化")
        template_build = build / "SwApi.exe"
        run_checked([env["csc"], "/nologo", "/utf8output", "/platform:x64", "/codepage:65001",
                     *["/r:" + str(build / name) for name in TOKENS],
                     "/out:" + str(template_build), str(TEMPLATE)], build)
        need(template_build.is_file(), "缺少模板编译产物")
        variants = expand(RECIPE)
        need(set(variants) == {"A", "B"}, "缺少 A/B 计划")
        return {
            "year": year, "interop_version": signatures[0]["version"], "references": signatures,
            "compiler_sha256": native.checksum(Path(env["csc"])),
            "compiled_x64": {"Native.cs": native.checksum(runner), "SwApi.cs": native.checksum(template_build)},
            "validations": [validate_variant(runner, key, variants[key]) for key in ("A", "B")],
            "status": "COMPILED_AND_VALIDATED_WITHOUT_COM",
        }


def main():
    parser = argparse.ArgumentParser(description="校验每年版签名、编译固定脚本和模板、复核 A/B 离线计划")
    parser.add_argument("--refs", nargs=2, metavar=("YEAR", "DIRECTORY"), required=True, action="append")
    parser.add_argument("--out", type=Path, required=True, help="全新 JSON 文件路径")
    args = parser.parse_args()
    need(not args.out.exists() and args.out.suffix.lower() == ".json", "请指定新的 JSON 报告路径")
    releases = {}
    for year, folder in args.refs:
        need(re.fullmatch(r"[0-9]{4}", year) and int(year) in MAJOR, "仅支持 2019、2022 至 2026")
        need(int(year) not in releases, f"重复年版 {year}")
        releases[int(year)] = Path(folder)
    inputs = [ROOT / "scripts/Native.cs", TEMPLATE, RECIPE, ROOT / "assets/acceptance-set.json",
              ROOT / "scripts/check_versions.py", ROOT / "scripts/native.py", ROOT / "scripts/model.py",
              ROOT / "scripts/series.py"]
    report = {
        "scope": "Compile and numeric plan validation only. No SOLIDWORKS COM or desktop session.",
        "source_sha256": {p.relative_to(ROOT).as_posix(): native.checksum(p) for p in inputs},
        "releases": [],
    }
    for year, directory in sorted(releases.items()):
        row = check_release(year, directory)
        report["releases"].append(row)
        print(year, row["interop_version"], row["status"], flush=True)
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write("\n")
    need(json.loads(args.out.read_text(encoding="utf-8")) == report, "报告回读失败")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
