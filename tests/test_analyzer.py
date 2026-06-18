from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seclens.agents.analyzer import analyze_case
from seclens.parsers.input_loader import load_case
from seclens.web import _case_from_payload, _result_payload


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

    def test_web_payload_generates_report(self) -> None:
        case = _case_from_payload(
            {
                "case_id": "WEB-001",
                "title": "扫码验证账号",
                "source_type": "screenshot_qr",
                "urls": "hxxp://verify-login.test/account",
                "text": "请立即扫码验证账户，否则账号冻结。",
                "screenshot_text": "企业邮箱登录 验证账户 密码",
            }
        )
        result = analyze_case(case)
        payload = _result_payload(result)
        self.assertIn("report_markdown", payload)
        self.assertGreater(payload["risk_score"], 0)
        self.assertTrue(payload["findings"])


if __name__ == "__main__":
    unittest.main()
