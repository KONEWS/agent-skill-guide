import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "check-csv-keys"


class CsvKeysTests(unittest.TestCase):
    def run_check(self, path, column="order_id", extra=()):
        before = path.read_bytes()
        result = subprocess.run(
            [sys.executable, SKILL / "scripts" / "check.py", path, "--column", column, *extra],
            capture_output=True, encoding="utf-8", timeout=10,
        )
        self.assertEqual(path.read_bytes(), before)
        return result

    def test_sample(self):
        result = self.run_check(SKILL / "assets" / "orders.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "rows": 3, "duplicate_records": 1, "examples": [[1, 3]],
        })

    def test_counts_only_and_invalid_limit(self):
        path = SKILL / "assets" / "orders.csv"
        result = self.run_check(path, extra=("--max-examples", "0"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "rows": 3, "duplicate_records": 1, "examples": [],
        })
        for limit in ("-1", "6", "many"):
            with self.subTest(limit=limit):
                result = self.run_check(path, extra=("--max-examples", limit))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")

    def test_record_numbers_and_text_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "订单 1.csv"
            path.write_text('编号,商品\n001,甲\n1,"多\n行"\n 001 ,乙\na,丙\nA,丁\n',
                            encoding="utf-8-sig")
            result = self.run_check(path, "编号")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {
                "rows": 5, "duplicate_records": 1, "examples": [[1, 3]],
            })

    def test_counts_every_repeat_but_limits_examples(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "orders.csv"
            path.write_text("order_id\n" + "private-value\n" * 8, encoding="utf-8")
            result = self.run_check(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("private-value", result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout), {
                "rows": 8, "duplicate_records": 7, "examples": [[1, i] for i in range(2, 7)],
            })

    def test_valid_without_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "orders.csv"
            for rows, content in [(0, ""), (2, "001\n002\n")]:
                with self.subTest(rows=rows):
                    path.write_text("order_id\n" + content, encoding="utf-8")
                    result = self.run_check(path)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), {
                        "rows": rows, "duplicate_records": 0, "examples": [],
                    })

    def test_bad_input_never_produces_a_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "orders.csv"
            for data in (b"", b"id\n1", b"order_id,order_id\n1,2", b"order_id\n ",
                         b"order_id,item\n1", b'order_id\n"1', b"order_id\n\xff"):
                with self.subTest(data=data):
                    path.write_bytes(data)
                    result = self.run_check(path)
                    self.assertEqual(result.returncode, 2)
                    self.assertTrue(result.stderr)
                    self.assertEqual(result.stdout, "")
