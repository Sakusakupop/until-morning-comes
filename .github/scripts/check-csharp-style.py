"""Check tracked C# files in Assets/Scripts with the repository's EditorConfig settings."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


UNITY_ROOT = "until-morning-comes"
ASSETS = f"{UNITY_ROOT}/Assets"
SCRIPTS = f"{ASSETS}/Scripts"
PROJECT = "CSharpStyle.csproj"
PROJECT_CONTENT = f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <RestoreSources>$(MSBuildProjectDirectory)</RestoreSources>
    <NuGetAudit>false</NuGetAudit>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="{SCRIPTS}/**/*.cs" />
  </ItemGroup>
</Project>
"""


def tracked_files():
    paths = subprocess.check_output([
        "git", "ls-files", "-z", "--",
        ".editorconfig", f"{UNITY_ROOT}/.editorconfig", f"{ASSETS}/.editorconfig",
        f":(glob){SCRIPTS}/**/*.cs", f":(glob){SCRIPTS}/**/.editorconfig",
    ])
    return [Path(os.fsdecode(path)) for path in paths.split(b"\0") if path]


def escape_annotation(value):
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def report_violation(path, change, severity):
    line = change["LineNumber"]
    column = change["CharNumber"]
    diagnostic = change["DiagnosticId"]
    message = change["FormatDescription"]
    if os.environ.get("GITHUB_ACTIONS") == "true":
        file = escape_annotation(path).replace(":", "%3A").replace(",", "%2C")
        print(f"::{severity} file={file},line={line},col={column},title={diagnostic}::"
              f"{escape_annotation(message)}")
    else:
        print(f"{path}:{line}:{column}: {diagnostic} {message}")


def check_format(workspace, kind, *options):
    report = workspace / f"{kind}-report"
    result = subprocess.run(
        ["dotnet", "format", kind, *options, "--verify-no-changes",
         "--include-generated", "--report", str(report)],
        cwd=workspace, capture_output=True, text=True, errors="replace",
    )
    report_file = report / "format-report.json"
    if result.returncode not in (0, 2) or not report_file.is_file():
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        raise RuntimeError(f"dotnet format {kind} failed to produce a usable report")

    changes = json.loads(report_file.read_text(encoding="utf-8"))
    failed = False
    for document in changes:
        path = Path(document["FilePath"]).relative_to(workspace).as_posix()
        for change in document["FileChanges"]:
            if kind == "whitespace":
                severity = "error"
            else:
                level = change["FormatDescription"].split(maxsplit=1)[0]
                severity = {"info": "notice", "warning": "warning", "error": "error"}[level]
            report_violation(path, change, severity)
            failed |= severity == "error"
    return failed


def main():
    paths = tracked_files()
    if not any(path.suffix == ".cs" for path in paths):
        print(f"No tracked C# files in {SCRIPTS}/.")
        return 0

    # Preserve EditorConfig discovery and keep Unity-generated project files out of the check.
    with TemporaryDirectory(prefix="unity-csharp-style-") as directory:
        workspace = Path(directory).resolve()
        for path in paths:
            destination = workspace / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)

        whitespace_failed = check_format(workspace, "whitespace", ".", "--folder")
        (workspace / PROJECT).write_text(PROJECT_CONTENT, encoding="utf-8")
        subprocess.run(["dotnet", "restore", PROJECT, "--verbosity", "quiet"],
                       cwd=workspace, check=True)
        # These fixes can break Unity's overloaded null checks or serialized fields.
        style_failed = check_format(
            workspace, "style", PROJECT, "--no-restore", "--severity", "info",
            "--exclude-diagnostics", "IDE0031", "IDE0044",
        )
        return int(whitespace_failed or style_failed)


if __name__ == "__main__":
    sys.exit(main())
