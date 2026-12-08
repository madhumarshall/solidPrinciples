from __future__ import annotations

import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catalog import SolidCatalog
from live_debugger import run_java, run_python
from snippets.java_catalog import JAVA_EXAMPLES
from snippets.python_catalog import PYTHON_EXAMPLES
from runManuallyUi import create_server


class SolidPrinciplesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = SolidCatalog()

    def test_catalog_has_all_principles(self) -> None:
        self.assertEqual([item["short"] for item in self.catalog.principles],
                         ["SRP", "OCP", "LSP", "ISP", "DIP"])
        for principle in self.catalog.principles:
            self.assertTrue(principle["definition"])
            self.assertTrue(principle["smell"])
            self.assertTrue(principle["useCases"])

    def test_every_principle_has_bad_and_good_in_both_languages(self) -> None:
        ids = set(self.catalog.by_id)
        self.assertEqual(set(JAVA_EXAMPLES), ids)
        self.assertEqual(set(PYTHON_EXAMPLES), ids)
        for examples in [*JAVA_EXAMPLES.values(), *PYTHON_EXAMPLES.values()]:
            self.assertEqual(set(examples), {"bad", "good"})

    def test_all_python_programs_run(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for principle_id, variants in PYTHON_EXAMPLES.items():
                for variant, source in variants.items():
                    with self.subTest(principle=principle_id, variant=variant):
                        path = root / f"{principle_id}_{variant}.py"
                        path.write_text(source, encoding="utf-8")
                        completed = subprocess.run(
                            [sys.executable, str(path)],
                            capture_output=True, text=True, timeout=10, check=False,
                        )
                        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_all_java_programs_compile_and_run(self) -> None:
        import shutil
        javac, java = shutil.which("javac"), shutil.which("java")
        if not javac or not java:
            self.skipTest("JDK unavailable")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for principle_id, variants in JAVA_EXAMPLES.items():
                for variant, source in variants.items():
                    with self.subTest(principle=principle_id, variant=variant):
                        folder = root / f"{principle_id}_{variant}"
                        folder.mkdir()
                        path = folder / "Main.java"
                        path.write_text(source, encoding="utf-8")
                        compiled = subprocess.run(
                            [javac, str(path)],
                            capture_output=True, text=True, timeout=30, check=False,
                        )
                        self.assertEqual(compiled.returncode, 0, compiled.stderr)
                        executed = subprocess.run(
                            [java, "-cp", str(folder), "Main"],
                            capture_output=True, text=True, timeout=10, check=False,
                        )
                        self.assertEqual(executed.returncode, 0, executed.stderr)

    def test_live_traces(self) -> None:
        python_result = run_python(PYTHON_EXAMPLES["srp"]["good"])
        self.assertTrue(python_result["ok"])
        self.assertTrue(python_result["events"])
        import shutil
        if not shutil.which("jdb"):
            return
        java_result = run_java(JAVA_EXAMPLES["dip"]["good"])
        self.assertTrue(java_result["ok"], java_result["error"])
        self.assertGreater(len(java_result["events"]), 1)

    def test_cli_show_and_list(self) -> None:
        shown = subprocess.run(
            [
                sys.executable, str(ROOT / "runManually.py"),
                "--language", "python",
                "--principle", "srp",
                "--variant", "good",
                "--show-program",
            ],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("SRP - GOOD / refactored - Python", shown.stdout)
        listed = subprocess.run(
            [
                sys.executable, str(ROOT / "runManually.py"),
                "--language", "java", "--list",
            ],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("ISP", listed.stdout)

    def test_ui_catalog_api_and_quit(self) -> None:
        server = create_server()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(base + "/", timeout=5) as response:
                page = response.read().decode()
            self.assertIn("Search topics", page)
            self.assertIn("Quit server", page)
            self.assertIn("never executed", page)
            self.assertIn("Latest Updates", page)
            with mock.patch("runManuallyUi.check_latest_updates", return_value={
                "academy": "test", "checked_at": "now", "status": "fallback",
                "online": False, "sources": [], "limitation": "test",
            }):
                with urllib.request.urlopen(base + "/api/latest-updates", timeout=5) as response:
                    self.assertEqual(__import__("json").load(response)["status"], "fallback")
            with urllib.request.urlopen(base + "/api/catalog", timeout=5) as response:
                payload = __import__("json").loads(response.read())
            ids = {topic["id"] for group in payload["groups"] for topic in group["topics"]}
            self.assertEqual(ids, set(self.catalog.by_id))
            for topic_id in ids:
                with urllib.request.urlopen(base + "/api/topic/" + topic_id, timeout=5) as response:
                    topic = __import__("json").loads(response.read())
                self.assertEqual(
                    {item["code"] for item in topic["examples"]},
                    {
                        *JAVA_EXAMPLES[topic_id].values(),
                        *PYTHON_EXAMPLES[topic_id].values(),
                    },
                )
            request = urllib.request.Request(base + "/quit", method="POST")
            with urllib.request.urlopen(request, timeout=5) as response:
                self.assertEqual(response.status, 200)
            thread.join(5)
            self.assertFalse(thread.is_alive())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(5)


if __name__ == "__main__":
    unittest.main()
