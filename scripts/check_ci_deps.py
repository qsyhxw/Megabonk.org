#!/usr/bin/env python3
"""Static CI workflow & Python dependency guard (stdlib-only, SOP v3.46 / v3.60 / v3.70).

Verifies that:
  1. Every GitHub Actions workflow checked has no duplicate step `id:` values
     within the same job (case-insensitive, ignoring `run:` block scalars and
     nested `with:`/`env:` maps), preventing 0-second YAML validation failures.
  2. Every Python script executed by checked workflows only imports stdlib,
     local repo modules, or packages explicitly installed earlier in that job.
  3. Optional `--release-entry <file.mjs|js>` and `--script <file.py>` targets
     (optionally narrowed by `--game <keyword>`) verify that local release
     orchestrators (e.g. `scripts/validate-release.mjs`) and section validators
     (`scripts/check_*.py`) only import Python stdlib or local modules—preventing
     third-party imports such as `bs4`/`PIL` from breaking clean CI or read-only
     cross-model audit sandboxes.

Usage:
  python scripts/check_ci_deps.py --root . --all-workflows
  python scripts/check_ci_deps.py --root . --release-entry scripts/validate-release.mjs --game witchbrook
  python scripts/check_ci_deps.py --root . --script scripts/check_witchbrook.py
  python scripts/check_ci_deps.py --self-test
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
import tempfile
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
JS_PY_CALL_RE = re.compile(
    r"""(?:execFileSync|spawnSync|execFile|spawn)\s*\(\s*['"]python3?['"]\s*,\s*\[([^\]]+)\]""",
    re.S,
)
JS_STR_LIT_RE = re.compile(r"""['"]([^'"]+\.py)['"]""")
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


BLOCK_SCALAR_RE = re.compile(r"^[A-Za-z0-9_.-]+\s*:\s*[|>][+-]?(?:\d+[+-]?)?\s*(?:#.*)?$")
STEP_ID_RE = re.compile(r"^id\s*:\s*(\"[^\"]+\"|'[^']+'|[^\s#]+)")
STEP_NAME_RE = re.compile(r"^name\s*:\s*(.+)$")


def find_duplicate_step_ids(workflow_path: Path) -> list[str]:
    """Detect duplicate step `id:` values within the same job (stdlib-only)."""
    lines = workflow_path.read_text(encoding="utf-8", errors="replace").splitlines()
    findings: list[str] = []
    in_jobs = False
    jobs_indent = -1
    cur_job: str | None = None
    cur_job_indent = -1
    in_steps = False
    steps_indent = -1
    step_item_indent = -1
    step_prop_indent = -1
    seen_ids: dict[str, tuple[int, str, str]] = {}
    cur_step_idx = 0
    cur_step_name = ""
    cur_step_id = ""
    cur_step_id_line = 0

    def flush_step() -> None:
        nonlocal cur_step_name, cur_step_id, cur_step_id_line
        if cur_job is not None and cur_step_id:
            key = cur_step_id.lower()
            label = cur_step_name or f"step-{cur_step_idx}"
            if key in seen_ids:
                prev_line, prev_id, prev_label = seen_ids[key]
                findings.append(
                    f"[{workflow_path.name} / {cur_job}] duplicate step id '{cur_step_id}' "
                    f"(line {prev_line} '{prev_label}' id='{prev_id}' and line {cur_step_id_line} '{label}')"
                )
            else:
                seen_ids[key] = (cur_step_id_line, cur_step_id, label)
        cur_step_name = ""
        cur_step_id = ""
        cur_step_id_line = 0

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
            flush_step()
            break

        if cur_job_indent == -1 and stripped.endswith(":") and not stripped.startswith("-"):
            cur_job_indent = indent
        if indent == cur_job_indent and stripped.endswith(":") and not stripped.startswith("-"):
            flush_step()
            cur_job = stripped[:-1].strip()
            in_steps = False
            steps_indent = -1
            step_item_indent = -1
            step_prop_indent = -1
            seen_ids = {}
            cur_step_idx = 0
            i += 1
            continue

        if cur_job is None:
            i += 1
            continue

        if in_steps and indent <= steps_indent:
            flush_step()
            in_steps = False
            steps_indent = -1
            step_item_indent = -1
            step_prop_indent = -1

        if not in_steps:
            if indent > cur_job_indent and stripped == "steps:":
                in_steps = True
                steps_indent = indent
                step_item_indent = -1
                step_prop_indent = -1
            i += 1
            continue

        # Inside steps:
        if step_item_indent == -1 and (stripped.startswith("- ") or stripped == "-"):
            step_item_indent = indent

        prop_text = ""
        prop_indent = -1
        if indent == step_item_indent and (stripped.startswith("- ") or stripped == "-"):
            flush_step()
            cur_step_idx += 1
            step_prop_indent = -1
            if stripped == "-":
                i += 1
                continue
            after_dash = stripped[1:]
            lead_spaces = len(after_dash) - len(after_dash.lstrip(" "))
            prop_text = after_dash.lstrip(" ")
            prop_indent = indent + 1 + lead_spaces
            step_prop_indent = prop_indent
        elif step_item_indent != -1 and indent > step_item_indent:
            if step_prop_indent == -1:
                step_prop_indent = indent
            if indent == step_prop_indent:
                prop_text = stripped
                prop_indent = indent
            else:
                # Nested property (e.g. inside with:, env:, or block scalar)
                i += 1
                continue
        else:
            i += 1
            continue

        # Skip YAML block scalars (e.g. run: |, script: >-) so embedded `id:` text is ignored
        if BLOCK_SCALAR_RE.match(prop_text):
            i += 1
            while i < n:
                braw = lines[i]
                bstripped = braw.strip()
                if not bstripped:
                    i += 1
                    continue
                bindent = len(braw) - len(braw.lstrip(" "))
                if bindent <= prop_indent:
                    break
                i += 1
            continue

        m_name = STEP_NAME_RE.match(prop_text)
        if m_name:
            cur_step_name = m_name.group(1).strip().strip("'\"")
        else:
            m_id = STEP_ID_RE.match(prop_text)
            if m_id:
                cur_step_id = m_id.group(1).strip().strip("'\"")
                cur_step_id_line = i + 1

        i += 1

    flush_step()
    return findings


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


def _is_ref_date_expr(node: ast.AST) -> bool:
    """Return True if an AST expression references a change_reference string or its [:10] date prefix."""
    if isinstance(node, ast.Subscript):
        if _is_ref_date_expr(node.value):
            return True
        sl = node.slice
        if isinstance(sl, ast.Slice) and isinstance(sl.upper, ast.Constant) and sl.upper.value == 10:
            return True
    if isinstance(node, ast.Name):
        low = node.id.lower()
        return "ref" in low or "change_reference" in low
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
            if node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == "change_reference":
                return True
        if isinstance(node.func, ast.Name) and node.func.id == "str" and node.args:
            return _is_ref_date_expr(node.args[0])
    return False


def _is_change_ref_subscript(node: ast.AST) -> bool:
    if not isinstance(node, ast.Subscript):
        return False
    sl = node.slice
    return isinstance(sl, ast.Constant) and sl.value == "change_reference"


def check_change_reference_guards(script_path: Path, root: Path) -> list[str]:
    """Verify writes to config['change_reference'] use a strict '<' date-prefix guard (SOP v3.75)."""
    rel = script_path.relative_to(root).as_posix() if script_path.is_relative_to(root) else str(script_path)
    parts = Path(rel).parts
    if script_path.name.startswith("test_") or "tests" in parts:
        return []
    try:
        src = script_path.read_text(encoding="utf-8", errors="replace")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(src, filename=str(script_path))
    except SyntaxError:
        return []

    parents: dict[ast.AST, ast.AST] = {}
    for p in ast.walk(tree):
        for child in ast.iter_child_nodes(p):
            parents[child] = p

    errors: list[str] = []
    for node in ast.walk(tree):
        targets: list[ast.AST] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
        if not any(_is_change_ref_subscript(t) for t in targets):
            continue

        guard_tests: list[ast.AST] = []
        cur: ast.AST | None = node
        while cur is not None:
            p = parents.get(cur)
            if p is None or isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                break
            if isinstance(p, ast.If) and cur in p.body:
                guard_tests.append(p.test)
            cur = p

        lineno = getattr(node, "lineno", 1)
        if not guard_tests:
            errors.append(
                f"{rel}:{lineno}: unconditional write to 'change_reference' "
                "(must guard with strict '<' YYYY-MM-DD date-prefix check)"
            )
            continue

        has_strict_lt = False
        has_bad_same_day = False
        for test in guard_tests:
            for sub in ast.walk(test):
                if not isinstance(sub, ast.Compare):
                    continue
                operands = [sub.left] + list(sub.comparators)
                if not any(_is_ref_date_expr(opnd) for opnd in operands):
                    continue
                for op, lhs, rhs in zip(sub.ops, operands, operands[1:]):
                    if isinstance(op, (ast.LtE, ast.Eq)):
                        if isinstance(op, ast.Eq) and (
                            (isinstance(rhs, ast.Constant) and rhs.value == "")
                            or (isinstance(lhs, ast.Constant) and lhs.value == "")
                        ):
                            continue
                        has_bad_same_day = True
                    elif isinstance(op, ast.Lt) and _is_ref_date_expr(lhs):
                        has_strict_lt = True
                    elif isinstance(op, ast.Gt) and _is_ref_date_expr(rhs):
                        has_strict_lt = True

        if has_bad_same_day:
            errors.append(
                f"{rel}:{lineno}: same-day overwrite (<= or ==) on 'change_reference' "
                "(use strict '<' date-prefix guard to avoid cross-section CI drift)"
            )
        elif not has_strict_lt:
            errors.append(
                f"{rel}:{lineno}: missing strict '<' date-prefix guard on 'change_reference'"
            )
    return errors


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
        errors.extend(check_change_reference_guards(cur, root))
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
    findings: list[str] = find_duplicate_step_ids(workflow_path)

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


def extract_release_entry_scripts(entry_path: Path, root: Path, game_filter: str = "") -> list[Path]:
    """Extract local Python scripts invoked by a JS/MJS release orchestrator (stdlib-only)."""
    raw = entry_path.read_text(encoding="utf-8", errors="replace")
    # Strip line and block comments to avoid matching commented-out legacy scripts.
    cleaned = re.sub(r"/\*[\s\S]*?\*/", " ", raw)
    cleaned = re.sub(r"(^|[^\:])//[^\n]*", r"\1", cleaned)
    found: list[Path] = []
    seen: set[Path] = set()
    kw = game_filter.strip().lower()
    kw_variants = {kw, kw.replace("-", "_"), kw.replace("_", "-")} if kw else set()

    for m in JS_PY_CALL_RE.finditer(cleaned):
        for sm in JS_STR_LIT_RE.finditer(m.group(1)):
            rel_str = sm.group(1).strip()
            cand = (root / rel_str).resolve()
            if not cand.is_file() or cand in seen:
                continue
            if kw_variants:
                rel_low = rel_str.lower()
                if not any(v in rel_low for v in kw_variants):
                    continue
            seen.add(cand)
            found.append(cand)
    return found


def check_release_entry(entry_path: Path, root: Path, game_filter: str = "") -> tuple[int, list[str]]:
    local_mods = discover_local_modules(root)
    scripts = extract_release_entry_scripts(entry_path, root, game_filter=game_filter)
    findings: list[str] = []
    label = entry_path.relative_to(root).as_posix() if entry_path.is_relative_to(root) else entry_path.name
    for sp in scripts:
        errs = check_script_tree(sp, root, set(), local_mods)
        for err in errs:
            findings.append(f"[release-entry {label}] {err}")
    return len(scripts), findings


def run_self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="check_ci_deps_test_") as td:
        root = Path(td)
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / "scripts").mkdir(parents=True)

        # 1. Pure stdlib script + third-party bs4 script
        (root / "scripts" / "check_alpha.py").write_text("import json\nfrom html.parser import HTMLParser\n", encoding="utf-8")
        (root / "scripts" / "check_legacy.py").write_text("from bs4 import BeautifulSoup\n", encoding="utf-8")
        (root / "scripts" / "validate-release.mjs").write_text(
            "import {execFileSync} from 'node:child_process';\n"
            "execFileSync('python', ['scripts/check_alpha.py'], {stdio:'inherit'});\n"
            "execFileSync('python', ['scripts/check_legacy.py'], {stdio:'inherit'});\n",
            encoding="utf-8",
        )

        # 2. Workflow with duplicate step id
        dup_wf = root / ".github" / "workflows" / "dup.yml"
        dup_wf.write_text(
            "name: dup\non: push\njobs:\n  ci:\n    runs-on: ubuntu-latest\n    steps:\n"
            "      - name: A\n        id: s1\n        run: echo ok\n"
            "      - name: B\n        id: S1\n        run: echo ok\n",
            encoding="utf-8",
        )
        dups = find_duplicate_step_ids(dup_wf)
        if len(dups) != 1:
            raise RuntimeError(f"Expected 1 duplicate step id, got {dups}")

        # 3. Release entry full scan catches legacy bs4
        cnt_all, err_all = check_release_entry(root / "scripts" / "validate-release.mjs", root)
        if cnt_all != 2 or len(err_all) != 1 or "bs4" not in err_all[0]:
            raise RuntimeError(f"Expected release-entry full scan to flag bs4: cnt={cnt_all}, errs={err_all}")

        # 4. Release entry --game filter checks only alpha and passes
        cnt_alpha, err_alpha = check_release_entry(root / "scripts" / "validate-release.mjs", root, game_filter="alpha")
        if cnt_alpha != 1 or err_alpha:
            raise RuntimeError(f"Expected game-filtered release-entry pass: cnt={cnt_alpha}, errs={err_alpha}")

        # 5. Direct --script check catches bs4 and passes stdlib
        local_mods = discover_local_modules(root)
        if check_script_tree(root / "scripts" / "check_alpha.py", root, set(), local_mods):
            raise RuntimeError("check_alpha.py should pass stdlib check")
        bad_errs = check_script_tree(root / "scripts" / "check_legacy.py", root, set(), local_mods)
        if len(bad_errs) != 1 or "bs4" not in bad_errs[0]:
            raise RuntimeError(f"check_legacy.py should fail on bs4: {bad_errs}")

        # 6. change_reference strict '<' date-prefix static guard (SOP v3.75)
        (root / "scripts" / "ref_ok.py").write_text(
            'def sync(cfg):\n'
            '    cur_ref = str(cfg.get("change_reference", ""))\n'
            '    if not cur_ref or cur_ref[:10] < "2026-12-23":\n'
            '        cfg["change_reference"] = "2026-12-23 ok"\n',
            encoding="utf-8",
        )
        (root / "scripts" / "ref_bare.py").write_text(
            'def sync(cfg):\n'
            '    cfg["change_reference"] = "2026-12-23 bare"\n',
            encoding="utf-8",
        )
        (root / "scripts" / "ref_lte.py").write_text(
            'def sync(cfg):\n'
            '    cur_ref = str(cfg.get("change_reference", ""))\n'
            '    if not cur_ref or cur_ref[:10] <= "2026-12-23":\n'
            '        cfg["change_reference"] = "2026-12-23 lte"\n',
            encoding="utf-8",
        )
        (root / "scripts" / "ref_eq.py").write_text(
            'def sync(cfg):\n'
            '    cur_ref = str(cfg.get("change_reference", ""))\n'
            '    if not cur_ref or cur_ref[:10] < "2026-12-23" or (cur_ref[:10] == "2026-12-23" and "X" not in cur_ref):\n'
            '        cfg["change_reference"] = "2026-12-23 eq"\n',
            encoding="utf-8",
        )
        if check_change_reference_guards(root / "scripts" / "ref_ok.py", root):
            raise RuntimeError("ref_ok.py should pass strict '<' change_reference guard")
        for fn, expect in (("ref_bare.py", "unconditional"), ("ref_lte.py", "same-day overwrite"), ("ref_eq.py", "same-day overwrite")):
            res = check_change_reference_guards(root / "scripts" / fn, root)
            if len(res) != 1 or expect not in res[0]:
                raise RuntimeError(f"{fn} expected '{expect}', got {res}")

    print("SELF_TEST_PASS: check_ci_deps.py (duplicate step id, release-entry JS->Python scan, --game filter, direct --script, change_reference strict '<' guard)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify CI & release Python scripts only use stdlib or declared pip packages.")
    ap.add_argument("--self-test", action="store_true", help="Run built-in regression self-test")
    ap.add_argument("--root", default="", help="Repository root (defaults to parent of scripts/ or cwd)")
    ap.add_argument("--workflow", action="append", default=[], help="Workflow path relative to root (repeatable)")
    ap.add_argument("--all-workflows", action="store_true", help="Scan all .github/workflows/*.yml files")
    ap.add_argument("--release-entry", action="append", default=[], help="JS/MJS release orchestrator (e.g. scripts/validate-release.mjs) to scan for invoked Python scripts")
    ap.add_argument("--script", action="append", default=[], help="Direct Python script path relative to root to verify stdlib-only imports (repeatable)")
    ap.add_argument("--game", default="", help="Optional game/section filter when scanning --release-entry")
    args = ap.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if args.root:
        root = Path(args.root).resolve()
    else:
        here = Path(__file__).resolve().parent
        root = here.parent if here.name == "scripts" else Path.cwd().resolve()

    explicit_non_wf = bool(args.release_entry or args.script)
    wf_paths: list[Path] = []
    if args.all_workflows:
        wf_dir = root / ".github" / "workflows"
        if wf_dir.is_dir():
            wf_paths = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))
    elif args.workflow:
        wf_paths = [(root / w).resolve() for w in args.workflow]
    elif not explicit_non_wf:
        default_wf = root / ".github" / "workflows" / "validate-integrations.yml"
        if default_wf.is_file():
            wf_paths = [default_wf]
        else:
            wf_dir = root / ".github" / "workflows"
            if wf_dir.is_dir():
                wf_paths = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))

    if not wf_paths and not explicit_non_wf:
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

    for rel_entry in args.release_entry:
        ep = (root / rel_entry).resolve()
        if not ep.is_file():
            all_findings.append(f"Missing release entry file: {rel_entry}")
            continue
        cnt, finds = check_release_entry(ep, root, game_filter=args.game)
        total_entries += cnt
        all_findings.extend(finds)

    if args.script:
        local_mods = discover_local_modules(root)
        for rel_script in args.script:
            sp = (root / rel_script).resolve()
            if not sp.is_file():
                all_findings.append(f"Missing Python script: {rel_script}")
                continue
            total_entries += 1
            for err in check_script_tree(sp, root, set(), local_mods):
                all_findings.append(f"[script {rel_script}] {err}")

    if all_findings:
        print(
            f"CI_DEPS_FAIL: {len(all_findings)} CI/release dependency issue(s) across "
            f"{len(wf_paths)} workflow(s), {len(args.release_entry)} release entry(s), {len(args.script)} direct script(s):",
            file=sys.stderr,
        )
        for item in all_findings:
            print("  -", item, file=sys.stderr)
        return 1

    print(
        f"CI_DEPS_PASS: {total_entries} script invocation(s) across {len(wf_paths)} workflow(s)"
        + (f", {len(args.release_entry)} release entry(s)" if args.release_entry else "")
        + (f", {len(args.script)} direct script(s)" if args.script else "")
        + " passed step-id and dependency checks."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
