"""Tests for the read-only desktop benchmark collector."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "desktop-benchmark.py"
SPEC = importlib.util.spec_from_file_location("nexus_desktop_benchmark", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
BENCHMARK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BENCHMARK)
read_cpu_ticks = BENCHMARK.read_cpu_ticks
calculate_cpu_busy_percent = BENCHMARK.calculate_cpu_busy_percent
read_memory = BENCHMARK.read_memory
read_processes = BENCHMARK.read_processes


class DesktopBenchmarkTests(unittest.TestCase):
    def test_reads_memory_and_cpu_counters(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "meminfo").write_text(
                "MemTotal:       1000 kB\nMemAvailable:    400 kB\n", encoding="ascii"
            )
            (root / "stat").write_text(
                "cpu  10 2 3 40 5 6 7 8 9 10\n", encoding="ascii"
            )
            self.assertEqual(read_memory(root), {"MemTotal": 1000, "MemAvailable": 400})
            self.assertEqual(read_cpu_ticks(root), (81, 45))

    def test_cpu_ticks_do_not_double_count_guest_time(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "stat").write_text(
                "cpu  10 2 3 40 5 6 7 8 900 1000\\n", encoding="ascii"
            )
            self.assertEqual(read_cpu_ticks(root), (81, 45))

    def test_cpu_ticks_reject_malformed_or_negative_counters(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for contents in ("", "cpu0 1 2 3 4\\n", "cpu 1 2 3\\n",
                             "cpu 1 2 nope 4\\n", "cpu 1 2 3 -4\\n"):
                with self.subTest(contents=contents):
                    (root / "stat").write_text(contents, encoding="ascii")
                    with self.assertRaises(ValueError):
                        read_cpu_ticks(root)

    def test_cpu_percentage_rejects_non_monotonic_or_inconsistent_counters(self):
        self.assertEqual(calculate_cpu_busy_percent(100, 40, 200, 90), 50.0)
        self.assertIsNone(calculate_cpu_busy_percent(100, 40, 100, 40))
        self.assertIsNone(calculate_cpu_busy_percent(100, 40, 200, 30))
        self.assertIsNone(calculate_cpu_busy_percent(100, 40, 150, 100))

    def test_processes_report_pss_and_sort_by_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for pid, name, rss, pss in (
                ("101", "desktop shell", 900, 300),
                ("202", "browser (renderer)", 700, 500),
            ):
                proc = root / pid
                proc.mkdir()
                (proc / "stat").write_text(f"{pid} ({name}) S 1 2 3\n", encoding="utf-8")
                (proc / "status").write_text(f"Name:\t{name}\nVmRSS:\t{rss} kB\n", encoding="ascii")
                (proc / "smaps_rollup").write_text(f"Rss: {rss} kB\nPss: {pss} kB\n", encoding="ascii")

            processes = read_processes(root)
            self.assertEqual([item["pid"] for item in processes], [202, 101])
            self.assertEqual(processes[0]["name"], "browser (renderer)")
            self.assertEqual(processes[0]["rss_kib"], 700)
            self.assertEqual(processes[0]["pss_kib"], 500)

    def test_process_without_smaps_rollup_falls_back_to_rss(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proc = root / "303"
            proc.mkdir()
            (proc / "stat").write_text("303 (legacy process) S 1 2 3\n", encoding="utf-8")
            (proc / "status").write_text("VmRSS:\t250 kB\n", encoding="ascii")
            result = read_processes(root)
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["rss_kib"], 250)
            self.assertNotIn("pss_kib", result[0])

    def test_ignores_processes_that_disappear_or_have_no_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "404").mkdir()
            (root / "not-a-pid").mkdir()
            (root / "404" / "stat").write_text("404 (empty) S 1 2 3\n", encoding="utf-8")
            (root / "404" / "status").write_text("Name: empty\n", encoding="ascii")
            self.assertEqual(read_processes(root), [])


if __name__ == "__main__":
    unittest.main()
