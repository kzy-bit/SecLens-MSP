from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seclens.agents.analyzer import analyze_case
from seclens.parsers.input_loader import load_case


class AnalyzerTests(unittest.TestCase):
    def test_bec_case_is_high_risk(self) -> None:
        case = load_case(ROOT / "samples" / "cases" / "bec_supplier_change.json")
        result = analyze_case(case)
        self.assertEqual(result.risk_level, "高危")
        self.assertGreaterEqual(result.risk_score, 75)
        self.assertTrue(any(ioc.kind == "url" for ioc in result.iocs))
        self.assertTrue(result.evidence)

    def test_benign_case_is_not_high_risk(self) -> None:
        case = load_case(ROOT / "samples" / "cases" / "benign_invoice.json")
        result = analyze_case(case)
        self.assertNotEqual(result.risk_level, "高危")
        self.assertLess(result.risk_score, 45)


if __name__ == "__main__":
    unittest.main()

