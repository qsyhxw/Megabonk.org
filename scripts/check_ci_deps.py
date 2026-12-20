#!/usr/bin/env python3
"""Static CI Python dependency guard (stdlib-only, SOP v3.46).

Verifies that every Python script executed by GitHub Actions workflows only
imports:
  1. Python standard library modules (sys.stdlib_module_names),
  2. Local repository modules/packages (e.g. scripts/*.py, tests/*.py), or
  3. Third-party packages explicitly installed earlier in the same workflow job
     via `pip install ...` (or requirements file installed in that job).

This prevents the classic "green on local Windows, red on clean Ubuntu CI"
failure when a script accidentally imports a locally installed package such as
Pillow (`from PIL import Image`) that the CI runner does not have.

Usage:
  python scripts/check_ci_deps.py
  python scripts/check_ci_deps.py --workflow .github/workflows/validate-integrations.yml
  python scripts/check_ci_deps.py --all-workflows
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
import warnings
from pathlib import Path

DIST_TO_IMPORT = {
    "beautifulsoup4": {"bs4"},
    "pillow": {"PIL"},
    "pyyaml": {"yaml"},
    "python-dateutil": {"dateutil"},
    "playwright": {"playwright"},
    "requests": {"requests"},
    "lxml": {"lxml"},
    "httpx": {"httpx"},
    "aiohttp": {"aiohttp"},
    "markdown": {"markdown"},
    "jinja2": {"jinja2"},
    "cryptography": {"cryptography"},
    "google-api-python-client": {"googleapiclient"},
    "google-auth": {"google"},
    "google-auth-oauthlib": {"google_auth_oauthlib"},
    "pydantic": {"pydantic"},
    "numpy": {"numpy"},
    "pandas": {"pandas"},
    "openpyxl": {"openpyxl"},
}

PY_SCRIPT_RE = re.compile(r"\bpython3?\s+(?:-[a-zA-Z]+\s+)*([A-Za-z0-9_./-]+\.py)\b")
PY_MOD_RE = re.compile(r"\bpython3?\s+-m\s+unittest\s+([A-Za-z0-9_.]+)")
SH_SCRIPT_RE = re.compile(r"\b(?:bash|sh)\s+(?:-[a-zA-Z]+\s+)*([A-Za-z0-9_./-]+\.sh)\b")
PIP_INSTALL_RE = re.compile(r"\b(?:python3?\s+-m\s+)?pip3?\s+install\b([^\n;&|]+)")
REQ_FILE_RE = re.compile(r"(?:-r|--requirement)\s+([^\s]+)")
PKG_SPEC_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")


def parse_workflow_jobs(workflow_path: Path) -> list[tuple[str, list[tuple[str, str]]]]:
    """Minimal stdlib parser returning [(job_name, [(step_name, run_script), ...])]."""
    lines = workflow_path.read_text(encoding="utf-8", errors="replace").splitlines()
    jobs: list[tuple[str, list[tuple[str, str]]]] = []
    in_jobs = False
    jobs_indent = -1
    cur_job: str | None = None
    cur_job_indent = -1
    cur_steps: list[tuple[str, str]] = []
    step_name = ""
    i = 0
    n = len(lines)

    while i < n:
        raw = lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if not in_jobs:
            if stripped == "jobs:":
                in_jobs = True
                jobs_indent = indent
            i += 1
            continue

        if indent <= jobs_indent:
            break

        # Detect job header: one level inside jobs:
        if cur_job_indent == -1 and stripped.endswith(":"):
            cur_job_indent = indent
        if indent == cur_job_indent and stripped.endswith(":") and not stripped.startswith("-"):
            if cur_job is not None:
                jobs.append((cur_job, cur_steps))
            cur_job = stripped[:-1].strip()
            cur_steps = []
            step_name = ""
            i += 1
            continue

        # Detect step name
        m_name = re.match(r"^(?:-\s+)?name:\s*(.+)$", stripped)
        if m_name:
            step_name = m_name.group(1).strip().strip("'\"")
            i += 1
            continue

        # Detect run block or inline run
        m_run = re.match(r"^(?:-\s+)?run:\s*(.*)$", stripped)
        if m_run:
            rest = m_run.group(1).strip()
            run_indent = indent + (2 if stripped.startswith("-") else 0)
            if rest in ("|", ">", "|-", ">-", "|+", ">+"):
                block_lines: list[str] = []
                i += 1
                block_indent = None
                while i < n:
                    braw = lines[i]
                    bstripped = braw.strip()
                    if not bstripped:
                        block_lines.append("")
                        i += 1
                        continue
                    bindent = len(braw) - len(braw.lstrip(" "))
                    if bindent <= run_indent:
                        break
                    if block_indent is None:
                        block_indent = bindent
                    block_lines.append(braw[min(block_indent, bindent):])
                    i += 1
                cur_steps.append((step_name or f"step-{len(cur_steps)+1}", "\n".join(block_lines)))
                step_name = ""
                continue
            else:
                cur_steps.append((step_name or f"step-{len(cur_steps)+1}", rest))
                step_name = ""
                i += 1
                continue

        i += 1

    if cur_job is not None:
        jobs.append((cur_job, cur_steps))
    return jobs


def normalize_pkg_imports(pkg_name: str) -> set[str]:
    key = pkg_name.strip().lower().replace("_", "-")
    if key in DIST_TO_IMPORT:
        return set(DIST_TO_IMPORT[key])
    return {key.replace("-", "_")}


def extract_pip_packages(run_text: str, root: Path, _seen: set[Path] | None = None) -> set[str]:
    pkgs: set[str] = set()
    seen = _seen if _seen is not None else set()
    for sm in SH_SCRIPT_RE.finditer(run_text):
        sh_path = (root / sm.group(1)).resolve()
        if sh_path.is_file() and sh_path not in seen:
            seen.add(sh_path)
            pkgs |= extract_pip_packages(sh_path.read_text(encoding="utf-8", errors="replace"), root, seen)
    for m in PIP_INSTALL_RE.finditer(run_text):
        args_str = m.group(1)
        for rm in REQ_FILE_RE.finditer(args_str):
            req_path = root / rm.group(1).strip("'\"")
            if req_path.is_file():
                for line in req_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.split("#", 1)[0].strip()
                    if not line or line.startswith("-"):
                        continue
                    pm = PKG_SPEC_RE.match(line)
                    if pm:
                        pkgs |= normalize_pkg_imports(pm.group(1))
        cleaned = REQ_FILE_RE.sub(" ", args_str)
        for tok in cleaned.split():
            if tok.startswith("-") or tok.startswith("$") or "=" in tok and tok.startswith("--"):
                continue
            tok = tok.strip("'\"")
            pm = PKG_SPEC_RE.match(tok)
            if pm:
                pkgs |= normalize_pkg_imports(pm.group(1))
    return pkgs


def discover_local_modules(root: Path) -> set[str]:
    local: set[str] = set()
    for base in (root, root / "scripts", root / "tests"):
        if not base.is_dir():
            continue
        for p in base.iterdir():
            if p.is_file() and p.suffix == ".py":
                local.add(p.stem)
            elif p.is_dir() and not p.name.startswith("."):
                if (p / "__init__.py").is_file() or any(p.glob("*.py")):
                    local.add(p.name)
    return local


def _is_type_checking_guard(test: ast.expr) -> bool:
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    if isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING":
        return True
    return False


def _catches_import_error(handlers: list[ast.ExceptHandler]) -> bool:
    for h in handlers:
        if h.type is None:
            return True
        names: list[str] = []
        if isinstance(h.type, ast.Name):
            names.append(h.type.id)
        elif isinstance(h.type, ast.Tuple):
            for elt in h.type.elts:
                if isinstance(elt, ast.Name):
                    names.append(elt.id)
        if any(n in ("ImportError", "ModuleNotFoundError", "Exception") for n in names):
            return True
    return False


def collect_required_imports(py_path: Path) -> list[tuple[int, str]]:
    """Return [(lineno, top_level_module)] for unconditional imports in py_path."""
    source = py_path.read_text(encoding="utf-8", errors="replace")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        tree = ast.parse(source, filename=str(py_path))
    found: list[tuple[int, str]] = []

    def walk(stmts: list[ast.stmt]) -> None:
        for node in stmts:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found.append((node.lineno, alias.name.split(".", 1)[0]))
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    found.append((node.lineno, node.module.split(".", 1)[0]))
            elif isinstance(node, ast.If):
                if not _is_type_checking_guard(node.test):
                    walk(node.body)
                walk(node.orelse)
            elif isinstance(node, ast.Try):
                if not _catches_import_error(node.handlers):
                    walk(node.body)
                for h in node.handlers:
                    walk(h.body)
                walk(node.orelse)
                walk(node.finalbody)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.With, ast.AsyncWith, ast.For, ast.AsyncFor, ast.While)):
                walk(node.body)
                if hasattr(node, "orelse"):
                    walk(getattr(node, "orelse"))

    walk(tree.body)
    return found


def resolve_local_file(mod: str, root: Path, current_dir: Path) -> Path | None:
    for base in (current_dir, root / "scripts", root):
        cand = base / f"{mod}.py"
        if cand.is_file():
            return cand
        pkg = base / mod / "__init__.py"
        if pkg.is_file():
            return pkg
    return None


def check_script_tree(
    entry: Path,
    root: Path,
    allowed_third_party: set[str],
    local_mods: set[str],
) -> list[str]:
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    visited: set[Path] = set()
    stack = [entry.resolve()]
    errors: list[str] = []

    while stack:
        cur = stack.pop()
        if cur in visited or not cur.is_file():
            continue
        visited.add(cur)
        try:
            imports = collect_required_imports(cur)
        except SyntaxError as exc:
            rel = cur.relative_to(root).as_posix() if cur.is_relative_to(root) else str(cur)
            errors.append(f"{rel}:{exc.lineno}: SyntaxError ({exc.msg})")
            continue
        for lineno, mod in imports:
            if mod in stdlib or mod in allowed_third_party:
                continue
            if mod in local_mods:
                target = resolve_local_file(mod, root, cur.parent)
                if target is not None and target.resolve() not in visited:
                    stack.append(target.resolve())
                continue
            rel = cur.relative_to(root).as_posix() if cur.is_relative_to(root) else str(cur)
            errors.append(f"{rel}:{lineno}: undeclared third-party import '{mod}'")
    return errors


def check_workflow(workflow_path: Path, root: Path) -> tuple[int, list[str]]:
    local_mods = discover_local_modules(root)
    jobs = parse_workflow_jobs(workflow_path)
    checked_entries = 0
    findings: list[str] = []

    for job_name, steps in jobs:
        declared: set[str] = set()
        for step_name, run_text in steps:
            declared |= extract_pip_packages(run_text, root)
            scripts: list[Path] = []
            for m in PY_SCRIPT_RE.finditer(run_text):
                p = root / m.group(1)
                if p.is_file():
                    scripts.append(p)
            for m in PY_MOD_RE.finditer(run_text):
                mod_path = root / (m.group(1).replace(".", "/") + ".py")
                if mod_path.is_file():
                    scripts.append(mod_path)
            seen_step: set[Path] = set()
            for sp in scripts:
                rsp = sp.resolve()
                if rsp in seen_step:
                    continue
                seen_step.add(rsp)
                checked_entries += 1
                errs = check_script_tree(rsp, root, declared, local_mods)
                for err in errs:
                    findings.append(f"[{workflow_path.name} / {job_name} / {step_name}] {err}")
    return checked_entries, findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify CI Python scripts only use stdlib or declared pip packages.")
    ap.add_argument("--root", default="", help="Repository root (defaults to parent of scripts/ or cwd)")
    ap.add_argument("--workflow", action="append", default=[], help="Workflow path relative to root (repeatable)")
    ap.add_argument("--all-workflows", action="store_true", help="Scan all .github/workflows/*.yml files")
    args = ap.parse_args(argv)

    if args.root:
        root = Path(args.root).resolve()
    else:
        here = Path(__file__).resolve().parent
        root = here.parent if here.name == "scripts" else Path.cwd().resolve()

    wf_paths: list[Path] = []
    if args.all_workflows:
        wf_dir = root / ".github" / "workflows"
        if wf_dir.is_dir():
            wf_paths = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))
    elif args.workflow:
        wf_paths = [(root / w).resolve() for w in args.workflow]
    else:
        default_wf = root / ".github" / "workflows" / "validate-integrations.yml"
        if default_wf.is_file():
            wf_paths = [default_wf]
        else:
            wf_dir = root / ".github" / "workflows"
            if wf_dir.is_dir():
                wf_paths = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))

    if not wf_paths:
        print("CI_DEPS_SKIP: no workflow files found.")
        return 0

    total_entries = 0
    all_findings: list[str] = []
    for wf in wf_paths:
        if not wf.is_file():
            all_findings.append(f"Missing workflow file: {wf}")
            continue
        cnt, finds = check_workflow(wf, root)
        total_entries += cnt
        all_findings.extend(finds)

    if all_findings:
        print(f"CI_DEPS_FAIL: {len(all_findings)} undeclared dependency issue(s) across {len(wf_paths)} workflow(s):", file=sys.stderr)
        for item in all_findings:
            print("  -", item, file=sys.stderr)
        return 1

    print(f"CI_DEPS_PASS: {total_entries} script invocation(s) across {len(wf_paths)} workflow(s) use stdlib or declared deps.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
