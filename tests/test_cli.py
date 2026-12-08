"""CLI contract: exit codes 0 / 2 (blocked) / 3 (needs human) are what agents rely on."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest

import helpers
from helpers import ROOT, build_run, cleanup

CLI = [sys.executable, str(ROOT / "scripts" / "seo.py")]


def run_cli(*args):
    p = subprocess.run(CLI + [str(a) for a in args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class CliContract(unittest.TestCase):
    def test_validate_template_config(self):
        code, out, err = run_cli("validate-config", ROOT / "configs" / "project.config.template.yaml")
        self.assertEqual(code, 0, out + err)

    def test_require_gate_blocks_with_exit_2(self):
        run = build_run("brief")
        try:
            code, out, _ = run_cli("state", "require", "--run", run, "--gate", "brief_approved")
            self.assertEqual(code, 2)
            code, _, _ = run_cli("state", "approve", "--run", run, "--gate", "brief_approved", "--by", "Owner", "--quote", "Akceptuję brief")
            self.assertEqual(code, 0)
            code, _, _ = run_cli("state", "require", "--run", run, "--gate", "brief_approved")
            self.assertEqual(code, 0)
        finally:
            cleanup(run)

    def test_publication_gate_exit_codes(self):
        run = build_run("all")
        try:
            code, out, _ = run_cli("publication-gate", "--run", run)
            self.assertEqual(code, 3, out)            # ready, waiting for a human
            code, _, _ = run_cli("export", "--run", run, "--target", "markdown", "--out-dir", run.parent / "o")
            self.assertEqual(code, 2)                 # no final approval -> refused
        finally:
            cleanup(run)

    def test_serp_unavailable_cli(self):
        code, out, _ = run_cli("serp", "--keyword", "meta description", "--country", "PL", "--language", "pl", "--reason", "brak integracji")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["availability"], "UNAVAILABLE")

    def test_integrations_without_keys(self):
        code, out, _ = run_cli("integrations", "--config", ROOT / "configs" / "project.config.template.yaml")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
