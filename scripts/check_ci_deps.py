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
import json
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


_PRIVACY_STRUCT_ANCHORS = ("</body>", "</main>", "</article>", "</section>", "</html>")
_PRIVACY_EOL_STRS = ("\r\n", "\n", "\r")
_PRIVACY_WRITE_FUNCS = frozenset({"write_text", "write_bytes", "write_html", "write_preserving_eol"})


def _extract_const_str_hint(node: ast.AST, str_consts: dict[str, str]) -> str | None:
    """Best-effort static string extraction for literals, f-strings, and simple local bindings."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return str_consts.get(node.id)
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif isinstance(v, ast.FormattedValue):
                sub = _extract_const_str_hint(v.value, str_consts)
                parts.append(sub if sub is not None else "{expr}")
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        lh = _extract_const_str_hint(node.left, str_consts)
        rh = _extract_const_str_hint(node.right, str_consts)
        if lh is not None and rh is not None:
            return lh + rh
    if isinstance(node, ast.IfExp):
        bh = _extract_const_str_hint(node.body, str_consts)
        eh = _extract_const_str_hint(node.orelse, str_consts)
        if _is_safe_privacy_anchor(bh) and _is_safe_privacy_anchor(eh):
            return bh
        return None
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr == "compile" and node.args:
            return _extract_const_str_hint(node.args[0], str_consts)
    return None


def _is_safe_privacy_anchor(hint: str | None) -> bool:
    """Return True if a replacement target/pattern is safely scoped to an id= anchor, structural tag, or EOL."""
    if hint is None:
        return False
    if hint in _PRIVACY_EOL_STRS:
        return True
    low = hint.lower()
    if any(tag in low for tag in _PRIVACY_STRUCT_ANCHORS):
        return True
    if "id=" in low or 'id="' in low or "id='" in low:
        return True
    return False


def _expr_contains_privacy_path(node: ast.AST, path_vars: set[str]) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and "privacy-policy.html" in sub.value:
            return True
        if isinstance(sub, ast.Name) and sub.id in path_vars:
            return True
    return False


def _expr_is_full_privacy_read(node: ast.AST, path_vars: set[str], full_text_vars: set[str]) -> bool:
    """True when expr reads or decodes full privacy-policy.html content (excluding scoped slices/regex groups)."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        attr = node.func.attr
        recv = node.func.value
        if attr in ("read_text", "read_bytes"):
            return _expr_contains_privacy_path(recv, path_vars)
        if attr == "decode":
            return (
                (isinstance(recv, ast.Name) and recv.id in full_text_vars)
                or _expr_is_full_privacy_read(recv, path_vars, full_text_vars)
            )
        if attr == "replace":
            return (
                (isinstance(recv, ast.Name) and recv.id in full_text_vars)
                or _expr_is_full_privacy_read(recv, path_vars, full_text_vars)
            )
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
        return _expr_contains_privacy_path(node, path_vars)
    if isinstance(node, ast.Name) and node.id in full_text_vars:
        return True
    return False


def _scope_writes_privacy(stmts: list[ast.stmt], path_vars: set[str]) -> bool:
    for st in stmts:
        for sub in ast.walk(st):
            if isinstance(sub, ast.Call):
                if isinstance(sub.func, ast.Attribute) and sub.func.attr in _PRIVACY_WRITE_FUNCS:
                    if _expr_contains_privacy_path(sub.func.value, path_vars) or _expr_contains_privacy_path(sub, path_vars):
                        return True
                if isinstance(sub.func, ast.Name) and sub.func.id in _PRIVACY_WRITE_FUNCS:
                    if _expr_contains_privacy_path(sub, path_vars):
                        return True
                if isinstance(sub.func, ast.Name) and sub.func.id == "open":
                    if _expr_contains_privacy_path(sub, path_vars) and any(
                        isinstance(a, ast.Constant) and isinstance(a.value, str) and ("w" in a.value or "a" in a.value)
                        for a in list(sub.args[1:]) + [kw.value for kw in sub.keywords]
                    ):
                        return True
            elif isinstance(sub, ast.Return) and sub.value is not None:
                if _expr_contains_privacy_path(sub.value, path_vars):
                    return True
    return False


def check_privacy_policy_guards(script_path: Path, root: Path) -> list[str]:
    """Verify writes to privacy-policy.html never run unscoped whole-file .replace()/re.sub() (SOP v3.114)."""
    rel = script_path.relative_to(root).as_posix() if script_path.is_relative_to(root) else str(script_path)
    parts = Path(rel).parts
    if script_path.name.startswith("test_") or "tests" in parts:
        return []
    try:
        src = script_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    if "privacy-policy.html" not in src:
        return []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(src, filename=str(script_path))
    except SyntaxError:
        return []

    # Collect module-level string constants (e.g., MARKER = '</body>', ANCHOR = '<h2 id="...">')
    mod_consts: dict[str, str] = {}
    for st in tree.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            hint = _extract_const_str_hint(st.value, mod_consts)
            if hint is not None:
                mod_consts[st.targets[0].id] = hint

    scopes: list[list[ast.stmt]] = []
    top_non_defs = [s for s in tree.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    if top_non_defs:
        scopes.append(top_non_defs)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scopes.append(node.body)

    errors: list[str] = []

    def inspect_expr(expr: ast.AST, full_text_vars: set[str], str_consts: dict[str, str]) -> None:
        for sub in ast.walk(expr):
            if not isinstance(sub, ast.Call):
                continue
            # Rule A: unscoped whole-file str.replace()
            if isinstance(sub.func, ast.Attribute) and sub.func.attr == "replace" and sub.args:
                recv = sub.func.value
                # Unwrap chained .replace() calls on a full-text var
                base = recv
                while isinstance(base, ast.Call) and isinstance(base.func, ast.Attribute) and base.func.attr == "replace":
                    base = base.func.value
                if isinstance(base, ast.Name) and base.id in full_text_vars:
                    hint = _extract_const_str_hint(sub.args[0], str_consts)
                    if not _is_safe_privacy_anchor(hint):
                        ln = getattr(sub, "lineno", 1)
                        errors.append(
                            f"{rel}:{ln}: unscoped whole-file .replace() on privacy-policy.html "
                            "(slice the section by id=\"<slug>\" first or anchor with an explicit id=/closing-tag target)"
                        )
            # Rule B: unscoped whole-file re.sub() / re.subn() or compiled pat.sub() / pat.subn()
            if isinstance(sub.func, ast.Attribute) and sub.func.attr in ("sub", "subn"):
                if isinstance(sub.func.value, ast.Name) and sub.func.value.id == "re" and len(sub.args) >= 3:
                    target_arg = sub.args[2]
                    if isinstance(target_arg, ast.Name) and target_arg.id in full_text_vars:
                        pat_hint = _extract_const_str_hint(sub.args[0], str_consts)
                        if not _is_safe_privacy_anchor(pat_hint):
                            ln = getattr(sub, "lineno", 1)
                            errors.append(
                                f"{rel}:{ln}: unscoped whole-file re.{sub.func.attr}() on privacy-policy.html "
                                "(pattern must anchor an explicit id=\"<slug>\" section or closing tag)"
                            )
                elif isinstance(sub.func.value, ast.Name) and len(sub.args) >= 2:
                    target_arg = sub.args[1]
                    if isinstance(target_arg, ast.Name) and target_arg.id in full_text_vars:
                        pat_hint = str_consts.get(sub.func.value.id)
                        if not _is_safe_privacy_anchor(pat_hint):
                            ln = getattr(sub, "lineno", 1)
                            errors.append(
                                f"{rel}:{ln}: unscoped whole-file pattern.{sub.func.attr}() on privacy-policy.html "
                                "(compiled pattern must anchor an explicit id=\"<slug>\" section or closing tag)"
                            )

    for stmts in scopes:
        # Quick pre-check: does this scope mention privacy-policy.html at all?
        if not any(
            isinstance(c, ast.Constant) and isinstance(c.value, str) and "privacy-policy.html" in c.value
            for st in stmts for c in ast.walk(st)
        ):
            continue
        path_vars: set[str] = set()
        full_text_vars: set[str] = set()
        str_consts: dict[str, str] = dict(mod_consts)

        # First pass to collect path_vars so we can verify the scope actually writes privacy-policy.html
        for st in stmts:
            for sub in ast.walk(st):
                if isinstance(sub, ast.Assign):
                    if _expr_contains_privacy_path(sub.value, path_vars):
                        for t in sub.targets:
                            if isinstance(t, ast.Name):
                                path_vars.add(t.id)
        if not _scope_writes_privacy(stmts, path_vars):
            continue

        # Reset and walk sequentially to track variable rebindings cleanly
        path_vars = set()
        full_text_vars = set()

        def walk_block(block: list[ast.stmt]) -> None:
            for st in block:
                if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    continue
                if isinstance(st, ast.Assign):
                    inspect_expr(st.value, full_text_vars, str_consts)
                    is_pp_path = _expr_contains_privacy_path(st.value, path_vars) and not _expr_is_full_privacy_read(st.value, path_vars, full_text_vars)
                    is_pp_text = _expr_is_full_privacy_read(st.value, path_vars, full_text_vars)
                    hint = _extract_const_str_hint(st.value, str_consts)
                    for t in st.targets:
                        if isinstance(t, ast.Name):
                            name = t.id
                            if is_pp_text:
                                full_text_vars.add(name)
                                path_vars.discard(name)
                            elif is_pp_path:
                                path_vars.add(name)
                                full_text_vars.discard(name)
                            else:
                                path_vars.discard(name)
                                full_text_vars.discard(name)
                            if hint is not None:
                                str_consts[name] = hint
                            else:
                                str_consts.pop(name, None)
                elif isinstance(st, ast.AnnAssign) and st.value is not None:
                    inspect_expr(st.value, full_text_vars, str_consts)
                    if isinstance(st.target, ast.Name):
                        name = st.target.id
                        if _expr_is_full_privacy_read(st.value, path_vars, full_text_vars):
                            full_text_vars.add(name)
                        elif _expr_contains_privacy_path(st.value, path_vars):
                            path_vars.add(name)
                        else:
                            full_text_vars.discard(name)
                            path_vars.discard(name)
                        hint = _extract_const_str_hint(st.value, str_consts)
                        if hint is not None:
                            str_consts[name] = hint
                elif isinstance(st, ast.Expr):
                    inspect_expr(st.value, full_text_vars, str_consts)
                elif isinstance(st, ast.Return) and st.value is not None:
                    inspect_expr(st.value, full_text_vars, str_consts)
                elif isinstance(st, ast.If):
                    inspect_expr(st.test, full_text_vars, str_consts)
                    walk_block(st.body)
                    walk_block(st.orelse)
                elif isinstance(st, (ast.With, ast.AsyncWith)):
                    for item in st.items:
                        inspect_expr(item.context_expr, full_text_vars, str_consts)
                    walk_block(st.body)
                elif isinstance(st, (ast.For, ast.AsyncFor, ast.While)):
                    walk_block(st.body)
                    walk_block(st.orelse)
                elif isinstance(st, ast.Try):
                    walk_block(st.body)
                    for h in st.handlers:
                        walk_block(h.body)
                    walk_block(st.orelse)
                    walk_block(st.finalbody)

        walk_block(stmts)
    return errors


def _expr_mentions_games_index_groups(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and "games-index-groups.json" in sub.value:
            return True
    return False


def _expr_is_ids_filter_comp(node: ast.AST) -> bool:
    """Detect `[x for x in grp.get('ids', []) if x != ...]` or `[x for x in grp['ids'] if x != ...]`."""
    if not isinstance(node, ast.ListComp) or len(node.generators) != 1:
        return False
    gen = node.generators[0]
    if not gen.ifs:
        return False
    has_neq = any(
        isinstance(c, ast.Compare) and any(isinstance(op, (ast.NotEq, ast.NotIn)) for op in c.ops)
        for cond in gen.ifs
        for c in ast.walk(cond)
    )
    if not has_neq:
        return False
    it = gen.iter
    if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and it.func.attr == "get":
        if it.args and isinstance(it.args[0], ast.Constant) and it.args[0].value == "ids":
            return True
    if isinstance(it, ast.Subscript) and isinstance(it.slice, ast.Constant) and it.slice.value == "ids":
        return True
    return False


def check_games_index_groups_guards(script_path: Path, root: Path) -> list[str]:
    """Reject remove-then-append writes to shared data/games-index-groups.json `ids` arrays (SOP v3.124).

    Removing an existing game ID and appending it to the tail shifts shared group ordering and causes
    unrelated section builds to drift `games-index-groups.json` / `games/index.html` during full CI.
    Allowed: in-place preservation (`if GAME not in ids: ids.append(GAME)` or `list(dict.fromkeys(...))`),
    or explicit positional `.insert(...)`.
    """
    src = script_path.read_text(encoding="utf-8", errors="replace")
    if "games-index-groups.json" not in src:
        return []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        tree = ast.parse(src, filename=str(script_path))

    rel = script_path.relative_to(root).as_posix() if script_path.is_relative_to(root) else str(script_path)
    errors: list[str] = []

    scopes: list[list[ast.stmt]] = [tree.body]
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scopes.append(node.body)

    for stmts in scopes:
        if not any(_expr_mentions_games_index_groups(s) for s in stmts):
            continue
        filtered_vars: set[str] = set()
        inserted_vars: set[str] = set()
        append_sites: list[tuple[int, str]] = []

        def walk_scope(body: list[ast.stmt], guarded_not_in: set[str]) -> None:
            for st in body:
                if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    continue
                if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                    vname = st.targets[0].id
                    if _expr_is_ids_filter_comp(st.value):
                        filtered_vars.add(vname)
                    else:
                        filtered_vars.discard(vname)
                elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Attribute):
                    call = st.value
                    if isinstance(call.func.value, ast.Name):
                        vname = call.func.value.id
                        if call.func.attr == "remove":
                            filtered_vars.add(vname)
                        elif call.func.attr == "insert":
                            inserted_vars.add(vname)
                        elif call.func.attr == "append" and vname in filtered_vars and vname not in guarded_not_in:
                            append_sites.append((call.lineno, vname))
                elif isinstance(st, ast.If):
                    extra_guard: set[str] = set()
                    for sub in ast.walk(st.test):
                        if (
                            isinstance(sub, ast.Compare)
                            and len(sub.ops) == 1
                            and isinstance(sub.ops[0], ast.NotIn)
                            and len(sub.comparators) == 1
                            and isinstance(sub.comparators[0], ast.Name)
                        ):
                            extra_guard.add(sub.comparators[0].id)
                    walk_scope(st.body, guarded_not_in | extra_guard)
                    walk_scope(st.orelse, guarded_not_in)
                elif isinstance(st, (ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)):
                    walk_scope(st.body, guarded_not_in)
                    if hasattr(st, "orelse") and st.orelse:
                        walk_scope(st.orelse, guarded_not_in)
                elif isinstance(st, ast.Try):
                    walk_scope(st.body, guarded_not_in)
                    for h in st.handlers:
                        walk_scope(h.body, guarded_not_in)
                    walk_scope(st.orelse, guarded_not_in)
                    walk_scope(st.finalbody, guarded_not_in)

        walk_scope(stmts, set())
        for lineno, vname in append_sites:
            if vname not in inserted_vars:
                errors.append(
                    f"{rel}:{lineno}: games-index-groups.json remove-then-append on '{vname}' drifts shared group order; "
                    "preserve existing position in-place (`ids = list(dict.fromkeys(...)); if GAME not in ids: ids.append(GAME)`)"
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
        errors.extend(check_privacy_policy_guards(cur, root))
        errors.extend(check_games_index_groups_guards(cur, root))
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


def check_pages_routes_guard(root: Path) -> list[str]:
    """Enforce scoped allowlist _routes.json whenever _worker.js or functions/ exists (SOP v3.125).

    Prevents public pages and static assets from invoking Cloudflare Pages Functions
    and burning the account's 100k/day free tier quota.
    """
    has_worker = (root / "_worker.js").is_file()
    has_functions = (root / "functions").is_dir() and any((root / "functions").rglob("*"))
    if not has_worker and not has_functions:
        return []

    routes_path = root / "_routes.json"
    if not routes_path.is_file():
        return [
            "[pages-routes] Found _worker.js or functions/ without root _routes.json "
            "(Cloudflare Pages defaults to include=['/*'], causing every static asset to consume Functions quota; "
            "add a scoped allowlist _routes.json per SOP 00 §2.0 / 模板/_routes.example.json)."
        ]

    try:
        data = json.loads(routes_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"[pages-routes] Invalid JSON in _routes.json: {exc}"]

    if not isinstance(data, dict):
        return ["[pages-routes] _routes.json top-level value must be a JSON object"]

    findings: list[str] = []
    if data.get("version") != 1:
        findings.append(f"[pages-routes] _routes.json version must be 1, got {data.get('version')!r}")

    inc = data.get("include")
    exc_rules = data.get("exclude", [])
    if not isinstance(inc, list) or not inc:
        findings.append("[pages-routes] _routes.json 'include' must be a non-empty list")
        return findings
    if not isinstance(exc_rules, list):
        findings.append("[pages-routes] _routes.json 'exclude' must be a list")
        return findings

    if len(inc) + len(exc_rules) > 100:
        findings.append(f"[pages-routes] _routes.json combined include+exclude rules ({len(inc) + len(exc_rules)}) exceed Cloudflare Pages limit of 100")

    for bucket_name, bucket in (("include", inc), ("exclude", exc_rules)):
        for rule in bucket:
            if not isinstance(rule, str) or not rule.startswith("/") or len(rule) > 100:
                findings.append(f"[pages-routes] _routes.json {bucket_name} rule invalid (must start with '/' and <=100 chars): {rule!r}")
            elif bucket_name == "include" and rule.strip() in ("/*", "*"):
                findings.append(
                    "[pages-routes] _routes.json forbids catch-all include '/*' "
                    "(unlisted paths and 404 probes still burn Pages Functions daily quota; "
                    "use scoped internal/dynamic include rules instead)."
                )
    return findings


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

        # 7. privacy-policy.html section-scoped write guard (SOP v3.114)
        (root / "scripts" / "priv_ok_scoped.py").write_text(
            'import re\n'
            'from pathlib import Path\n'
            'def sync(root):\n'
            '    p = root / "privacy-policy.html"\n'
            '    txt = p.read_text(encoding="utf-8")\n'
            '    m = re.search(r\'(<h2 id="demo">.*?)(?=<h2|</main|$)\', txt, re.S)\n'
            '    if m:\n'
            '        sec = m.group(1).replace("AdSense", "NitroPay", 1)\n'
            '        txt = txt[:m.start(1)] + sec + txt[m.end(1):]\n'
            '    elif "id=\\"demo\\"" not in txt:\n'
            '        txt = txt.replace("</body>", \'<h2 id="demo">Demo</h2><p>OK</p></body>\', 1)\n'
            '    p.write_text(txt, encoding="utf-8")\n',
            encoding="utf-8",
        )
        (root / "scripts" / "priv_ok_resub.py").write_text(
            'import re\n'
            'def sync(root):\n'
            '    p = root / "privacy-policy.html"\n'
            '    txt = p.read_text(encoding="utf-8")\n'
            '    txt, n = re.subn(r\'<h2 id="demo">.*?</p>\', \'<h2 id="demo">Demo</h2><p>New</p>\', txt, count=1, flags=re.S)\n'
            '    p.write_text(txt, encoding="utf-8")\n',
            encoding="utf-8",
        )
        (root / "scripts" / "priv_bad_replace.py").write_text(
            'def sync(root):\n'
            '    p = root / "privacy-policy.html"\n'
            '    txt = p.read_text(encoding="utf-8")\n'
            '    old = "Ordinary page integrations inherit this site\'s existing AdSense."\n'
            '    txt = txt.replace(old, "NitroPay", 1)\n'
            '    p.write_text(txt, encoding="utf-8")\n',
            encoding="utf-8",
        )
        (root / "scripts" / "priv_bad_resub.py").write_text(
            'import re\n'
            'def sync(root):\n'
            '    p = root / "privacy-policy.html"\n'
            '    txt = p.read_text(encoding="utf-8")\n'
            '    txt = re.sub(r"AdSense", "NitroPay", txt, count=1)\n'
            '    p.write_text(txt, encoding="utf-8")\n',
            encoding="utf-8",
        )
        (root / "scripts" / "priv_ok_ternary.py").write_text(
            'def sync(root):\n'
            '    p = root / "privacy-policy.html"\n'
            '    txt = p.read_text(encoding="utf-8")\n'
            '    marker = "</main>" if "</main>" in txt else "</body>"\n'
            '    txt = txt.replace(marker, \'<h2 id="demo">Demo</h2><p>OK</p>\' + marker, 1)\n'
            '    p.write_text(txt, encoding="utf-8")\n',
            encoding="utf-8",
        )
        (root / "scripts" / "priv_bad_compiled.py").write_text(
            'import re\n'
            'def sync(root):\n'
            '    p = root / "privacy-policy.html"\n'
            '    txt = p.read_text(encoding="utf-8")\n'
            '    pat = re.compile(r"Ordinary page integrations.*?AdSense", re.S)\n'
            '    txt = pat.sub("NitroPay", txt, count=1)\n'
            '    p.write_text(txt, encoding="utf-8")\n',
            encoding="utf-8",
        )
        for fn in ("priv_ok_scoped.py", "priv_ok_resub.py", "priv_ok_ternary.py"):
            res = check_privacy_policy_guards(root / "scripts" / fn, root)
            if res:
                raise RuntimeError(f"{fn} should pass privacy-policy guard, got {res}")
        for fn, expect in (
            ("priv_bad_replace.py", "unscoped whole-file .replace()"),
            ("priv_bad_resub.py", "unscoped whole-file re.sub()"),
            ("priv_bad_compiled.py", "unscoped whole-file pattern.sub()"),
        ):
            res = check_privacy_policy_guards(root / "scripts" / fn, root)
            if len(res) != 1 or expect not in res[0]:
                raise RuntimeError(f"{fn} expected '{expect}', got {res}")

        # 8. games-index-groups.json in-place order guard (SOP v3.124)
        (root / "scripts" / "grp_ok_inplace.py").write_text(
            'import json\n'
            'def sync(root, game):\n'
            '    gp = root / "data/games-index-groups.json"\n'
            '    gobj = json.loads(gp.read_text(encoding="utf-8"))\n'
            '    for grp in gobj.get("groups", []):\n'
            '        if grp.get("id") == "pokemon":\n'
            '            ids = list(dict.fromkeys(grp.get("ids", [])))\n'
            '            if game not in ids:\n'
            '                ids.append(game)\n'
            '            grp["ids"] = ids\n',
            encoding="utf-8",
        )
        (root / "scripts" / "grp_ok_insert.py").write_text(
            'import json\n'
            'def sync(root, game):\n'
            '    gp = root / "data/games-index-groups.json"\n'
            '    gobj = json.loads(gp.read_text(encoding="utf-8"))\n'
            '    for grp in gobj.get("groups", []):\n'
            '        if grp.get("id") == "pokemon":\n'
            '            ids = [x for x in grp.get("ids", []) if x != game]\n'
            '            if "anchor" in ids:\n'
            '                ids.insert(ids.index("anchor"), game)\n'
            '            else:\n'
            '                ids.append(game)\n'
            '            grp["ids"] = ids\n',
            encoding="utf-8",
        )
        (root / "scripts" / "grp_bad_filter_append.py").write_text(
            'import json\n'
            'def sync(root, game):\n'
            '    gp = root / "data/games-index-groups.json"\n'
            '    gobj = json.loads(gp.read_text(encoding="utf-8"))\n'
            '    for grp in gobj.get("groups", []):\n'
            '        if grp.get("id") == "warcraft":\n'
            '            ids = [x for x in grp.get("ids", []) if x != game]\n'
            '            ids.append(game)\n'
            '            grp["ids"] = ids\n',
            encoding="utf-8",
        )
        (root / "scripts" / "grp_bad_remove_append.py").write_text(
            'import json\n'
            'def sync(root, game):\n'
            '    gp = root / "data/games-index-groups.json"\n'
            '    gobj = json.loads(gp.read_text(encoding="utf-8"))\n'
            '    for grp in gobj.get("groups", []):\n'
            '        ids = list(grp.get("ids", []))\n'
            '        if game in ids:\n'
            '            ids.remove(game)\n'
            '        ids.append(game)\n',
            encoding="utf-8",
        )
        for fn in ("grp_ok_inplace.py", "grp_ok_insert.py"):
            res = check_games_index_groups_guards(root / "scripts" / fn, root)
            if res:
                raise RuntimeError(f"{fn} should pass games-index-groups guard, got {res}")
        for fn in ("grp_bad_filter_append.py", "grp_bad_remove_append.py"):
            res = check_games_index_groups_guards(root / "scripts" / fn, root)
            if len(res) != 1 or "remove-then-append" not in res[0]:
                raise RuntimeError(f"{fn} expected remove-then-append error, got {res}")

        # 9. Cloudflare Pages _routes.json scoped allowlist guard (SOP v3.125)
        r_static = root / "pages_static"
        r_static.mkdir()
        if check_pages_routes_guard(r_static):
            raise RuntimeError("Pure static site without _worker.js/functions should pass pages-routes guard")

        r_missing = root / "pages_missing"
        r_missing.mkdir()
        (r_missing / "_worker.js").write_text("export default {};", encoding="utf-8")
        res_m = check_pages_routes_guard(r_missing)
        if len(res_m) != 1 or "without root _routes.json" not in res_m[0]:
            raise RuntimeError(f"Expected missing _routes.json failure, got {res_m}")

        r_catchall = root / "pages_catchall"
        r_catchall.mkdir()
        (r_catchall / "_worker.js").write_text("export default {};", encoding="utf-8")
        (r_catchall / "_routes.json").write_text(
            json.dumps({"version": 1, "include": ["/*"], "exclude": ["/assets/*"]}),
            encoding="utf-8",
        )
        res_c = check_pages_routes_guard(r_catchall)
        if len(res_c) != 1 or "forbids catch-all include '/*'" not in res_c[0]:
            raise RuntimeError(f"Expected catch-all '/*' failure, got {res_c}")

        r_badrule = root / "pages_badrule"
        (r_badrule / "functions").mkdir(parents=True)
        (r_badrule / "functions" / "_middleware.js").write_text("export function onRequest(c){return c.next();}", encoding="utf-8")
        (r_badrule / "_routes.json").write_text(
            json.dumps({"version": 1, "include": ["scripts/*"], "exclude": []}),
            encoding="utf-8",
        )
        res_b = check_pages_routes_guard(r_badrule)
        if len(res_b) != 1 or "must start with '/'" not in res_b[0]:
            raise RuntimeError(f"Expected invalid rule failure, got {res_b}")

        r_ok = root / "pages_ok"
        r_ok.mkdir()
        (r_ok / "_worker.js").write_text("export default {};", encoding="utf-8")
        (r_ok / "_routes.json").write_text(
            json.dumps({"version": 1, "include": ["/ads.txt", "/_private/*", "/*.md"], "exclude": []}),
            encoding="utf-8",
        )
        res_ok = check_pages_routes_guard(r_ok)
        if res_ok:
            raise RuntimeError(f"Expected valid scoped _routes.json pass, got {res_ok}")

    print("SELF_TEST_PASS: check_ci_deps.py (duplicate step id, release-entry JS->Python scan, --game filter, direct --script, change_reference strict '<' guard, privacy-policy scoped guard, games-index-groups in-place guard, pages _routes.json allowlist guard)")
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
        routes_finds = check_pages_routes_guard(root)
        if routes_finds:
            print(f"CI_DEPS_FAIL: {len(routes_finds)} Cloudflare Pages _routes.json issue(s):", file=sys.stderr)
            for item in routes_finds:
                print("  -", item, file=sys.stderr)
            return 1
        print("CI_DEPS_SKIP: no workflow files found (pages _routes.json guard passed).")
        return 0

    total_entries = 0
    all_findings: list[str] = []
    all_findings.extend(check_pages_routes_guard(root))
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
