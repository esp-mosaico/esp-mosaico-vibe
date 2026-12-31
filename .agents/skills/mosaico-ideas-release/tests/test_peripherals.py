"""Run from the skill root with python -B -m unittest discover -s tests."""
import copy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_peripherals import compare, read, summary, validate


class PeripheralReview(unittest.TestCase):
    def setUp(self):
        doc = (ROOT / "references/peripherals.md").read_text(encoding="utf8")
        base, target, host = [json.loads(s) for s in re.findall(r'\x60{3}json\n(.*?)\n\x60{3}', doc, re.S)]
        self.review = dict(baseline=base, results=target, host=host)
        self.target = target["cases"]
        self.observed = host["observed"]
        self.tested, = self.observed
        self.pending, = self.target.keys() - self.observed.keys()

    def test_documented_example_and_scope(self):
        self.assertEqual(summary(compare(self.review))["host_pending"], [self.pending])
        self.assertEqual(compare({"unchanged": "Same board and effective routes"}), [])
        for invalid in ({"unchanged": " "}, dict(self.review, unchanged="skip")):
            with self.assertRaises(ValueError):
                compare(invalid)

    def test_missing_output(self):
        del self.target[self.pending]
        with self.assertRaisesRegex(ValueError, "missing"):
            compare(self.review)

    def test_static_and_host_mismatch(self):
        for obj, key in [(self.target[self.pending], "actual"), (self.observed, self.tested)]:
            original = obj[key]
            obj[key] = "wrong route"
            with self.assertRaisesRegex(ValueError, "expected"):
                compare(self.review)
            obj[key] = original

    def test_missing_test_needs_reason(self):
        self.review["host"] = None
        with self.assertRaisesRegex(ValueError, "pending"):
            compare(self.review)
        self.target[self.tested]["pending"] = "Hardware-only driver"
        self.assertEqual(len(compare(self.review)), 2)

    def test_all_paths_tested(self):
        del self.target[self.pending]["pending"]
        self.observed[self.pending] = self.target[self.pending]["actual"]
        self.assertEqual(summary(compare(self.review))["host_pending"], [])

    def test_duplicate_case(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "results.json"
            path.write_text('{"cases":{"port":1,"port":2}}', encoding="utf8")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                read(path)

    def test_stale_evidence(self):
        record = dict(commit="rev", lock_sha256="lock", inputs_sha256="inputs", review=self.review)
        self.assertEqual(len(validate(record, "rev", "lock", "inputs")), 2)
        for field in ("commit", "inputs_sha256", "lock_sha256"):
            stale = copy.copy(record)
            stale[field] = "old"
            with self.assertRaises(ValueError):
                validate(stale, "rev", "lock", "inputs")
