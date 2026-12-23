"""Unit tests for scripts/check_ci_deps.py (stdlib-only CI dependency guard)."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_ci_deps as D  # noqa: E402


class CheckCiDepsTests(unittest.TestCase):
    def make_repo(self):
        d = Path(tempfile.mkdtemp(prefix="ci-deps-test-"))
        self.addCleanup(shutil.rmtree, d)
        (d / ".github" / "workflows").mkdir(parents=True)
        (d / "scripts").mkdir()
        return d

    def test_stdlib_only_passes(self):
        repo = self.make_repo()
        (repo / "scripts" / "build_ok.py").write_text(
            "import json\nimport struct\nfrom pathlib import Path\n",
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n      - name: Build\n        run: python scripts/build_ok.py\n",
            encoding="utf-8",
        )
        cnt, errs = D.check_workflow(wf, repo)
        self.assertEqual(cnt, 1)
        self.assertEqual(errs, [])

    def test_undeclared_pil_import_fails(self):
        repo = self.make_repo()
        (repo / "scripts" / "build_bad.py").write_text(
            "from pathlib import Path\nfrom PIL import Image\n",
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n      - name: Build\n        run: python scripts/build_bad.py\n",
            encoding="utf-8",
        )
        cnt, errs = D.check_workflow(wf, repo)
        self.assertEqual(cnt, 1)
        self.assertEqual(len(errs), 1)
        self.assertIn("undeclared third-party import 'PIL'", errs[0])

    def test_transitive_local_module_import_fails(self):
        repo = self.make_repo()
        (repo / "scripts" / "helper_mod.py").write_text(
            "import requests\n",
            encoding="utf-8",
        )
        (repo / "scripts" / "entry.py").write_text(
            "import helper_mod\n",
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n      - name: Build\n        run: python scripts/entry.py\n",
            encoding="utf-8",
        )
        _, errs = D.check_workflow(wf, repo)
        self.assertEqual(len(errs), 1)
        self.assertIn("helper_mod.py:1: undeclared third-party import 'requests'", errs[0])

    def test_declared_pip_and_shell_installer_pass_in_order(self):
        repo = self.make_repo()
        (repo / "scripts" / "install.sh").write_text(
            "#!/usr/bin/env bash\npython -m pip install pillow==10.4.0\n",
            encoding="utf-8",
        )
        (repo / "scripts" / "use_pil.py").write_text(
            "from PIL import Image\n",
            encoding="utf-8",
        )
        (repo / "scripts" / "use_bs4.py").write_text(
            "from bs4 import BeautifulSoup\n",
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n"
            "      - name: Install\n        run: bash scripts/install.sh\n"
            "      - name: Use PIL\n        run: python scripts/use_pil.py\n"
            "      - name: Use BS4\n        run: |\n"
            "          python -m pip install beautifulsoup4==4.14.3\n"
            "          python scripts/use_bs4.py\n",
            encoding="utf-8",
        )
        cnt, errs = D.check_workflow(wf, repo)
        self.assertEqual(cnt, 2)
        self.assertEqual(errs, [])

    def test_pip_install_after_usage_fails(self):
        repo = self.make_repo()
        (repo / "scripts" / "use_bs4.py").write_text("import bs4\n", encoding="utf-8")
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n"
            "      - name: Use too early\n        run: python scripts/use_bs4.py\n"
            "      - name: Install too late\n        run: python -m pip install beautifulsoup4==4.14.3\n",
            encoding="utf-8",
        )
        _, errs = D.check_workflow(wf, repo)
        self.assertEqual(len(errs), 1)
        self.assertIn("undeclared third-party import 'bs4'", errs[0])

    def test_optional_try_except_import_error_is_allowed(self):
        repo = self.make_repo()
        (repo / "scripts" / "opt.py").write_text(
            "try:\n    import yaml\nexcept ImportError:\n    yaml = None\n",
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n      - name: Optional\n        run: python scripts/opt.py\n",
            encoding="utf-8",
        )
        _, errs = D.check_workflow(wf, repo)
        self.assertEqual(errs, [])

    def test_change_reference_strict_lt_passes(self):
        repo = self.make_repo()
        (repo / "scripts" / "build_ok.py").write_text(
            'def sync(cfg):\n'
            '    cur_ref = str(cfg.get("change_reference", ""))\n'
            '    if not cur_ref or cur_ref[:10] < "2026-12-23":\n'
            '        cfg["change_reference"] = "2026-12-23 section"\n',
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n      - name: Build\n        run: python scripts/build_ok.py\n",
            encoding="utf-8",
        )
        _, errs = D.check_workflow(wf, repo)
        self.assertEqual(errs, [])

    def test_change_reference_same_day_eq_or_lte_or_bare_fails(self):
        repo = self.make_repo()
        (repo / "scripts" / "build_eq.py").write_text(
            'def sync(cfg):\n'
            '    cur_ref = str(cfg.get("change_reference", ""))\n'
            '    if not cur_ref or cur_ref[:10] < "2026-12-23" or (cur_ref[:10] == "2026-12-23" and "A" not in cur_ref):\n'
            '        cfg["change_reference"] = "2026-12-23 A"\n',
            encoding="utf-8",
        )
        (repo / "scripts" / "build_lte.py").write_text(
            'def sync(cfg):\n'
            '    cur_ref = str(cfg.get("change_reference", ""))\n'
            '    if not cur_ref or cur_ref[:10] <= "2026-12-23":\n'
            '        cfg["change_reference"] = "2026-12-23 B"\n',
            encoding="utf-8",
        )
        (repo / "scripts" / "build_bare.py").write_text(
            'def sync(cfg):\n'
            '    cfg["change_reference"] = "2026-12-23 C"\n',
            encoding="utf-8",
        )
        wf = repo / ".github" / "workflows" / "ci.yml"
        wf.write_text(
            "jobs:\n  build:\n    steps:\n"
            "      - name: Eq\n        run: python scripts/build_eq.py\n"
            "      - name: Lte\n        run: python scripts/build_lte.py\n"
            "      - name: Bare\n        run: python scripts/build_bare.py\n",
            encoding="utf-8",
        )
        _, errs = D.check_workflow(wf, repo)
        self.assertEqual(len(errs), 3)
        self.assertIn("same-day overwrite", errs[0])
        self.assertIn("same-day overwrite", errs[1])
        self.assertIn("unconditional write", errs[2])

    def test_repository_workflows_pass(self):
        rc = D.main(["--root", str(ROOT), "--all-workflows"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
