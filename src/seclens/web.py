from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from .agents.analyzer import analyze_case
from .models import AnalysisResult, CaseInput
from .parsers.input_loader import load_case
from .report.markdown import render_markdown

ROOT_DIR = Path(__file__).resolve().parents[2]
SAMPLE_DIR = ROOT_DIR / "samples" / "cases"


def run_web(host: str = "127.0.0.1", port: int = 8501) -> None:
    server = ThreadingHTTPServer((host, port), SecLensHandler)
    print(f"SecLens-MSP web app is running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


class SecLensHandler(BaseHTTPRequestHandler):
    server_version = "SecLensMSP/0.2"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send_text(INDEX_HTML, content_type="text/html; charset=utf-8")
            return
        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if parsed.path == "/health":
            self._send_json({"ok": True})
            return
        if parsed.path == "/api/samples":
            self._send_json(_sample_index())
            return
        if parsed.path.startswith("/api/samples/"):
            name = unquote(parsed.path.rsplit("/", 1)[-1])
            sample_path = SAMPLE_DIR / name
            if sample_path.suffix.lower() != ".json" or not sample_path.is_file():
                self._send_json({"error": "sample not found"}, status=404)
                return
            self._send_text(sample_path.read_text(encoding="utf-8"), content_type="application/json; charset=utf-8")
            return
        self._send_json({"error": "not found"}, status=404)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/analyze":
            self._send_json({"error": "not found"}, status=404)
            return

        try:
            payload = self._read_json()
            case = _case_from_payload(payload)
            result = analyze_case(case)
            self._send_json(_result_payload(result))
        except Exception as exc:
            self._send_json({"error": f"{exc.__class__.__name__}: {exc}"}, status=400)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length)
        if not raw:
            return {}
        return json.loads(raw.decode("utf-8"))

    def _send_json(self, data: Any, status: int = 200) -> None:
        encoded = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_text(self, text: str, content_type: str, status: int = 200) -> None:
        encoded = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def _case_from_payload(payload: dict[str, Any]) -> CaseInput:
    urls = payload.get("urls", [])
    if isinstance(urls, str):
        urls = [item.strip() for item in urls.replace(",", "\n").splitlines() if item.strip()]
    attachment_names = payload.get("attachment_names", [])
    if isinstance(attachment_names, str):
        attachment_names = [item.strip() for item in attachment_names.replace(",", "\n").splitlines() if item.strip()]

    return CaseInput(
        case_id=str(payload.get("case_id") or "WEB-CASE"),
        title=str(payload.get("title") or "未命名可疑事件"),
        source_type=str(payload.get("source_type") or "web"),
        sender=str(payload.get("sender") or ""),
        recipient=str(payload.get("recipient") or ""),
        text=str(payload.get("text") or ""),
        urls=[str(item) for item in urls],
        screenshot_text=str(payload.get("screenshot_text") or ""),
        attachment_names=[str(item) for item in attachment_names],
        notes=str(payload.get("notes") or ""),
    )


def _sample_index() -> list[dict[str, str]]:
    samples = []
    for path in sorted(SAMPLE_DIR.glob("*.json")):
        try:
            case = load_case(path)
            title = case.title
        except Exception:
            title = path.stem
        samples.append({"name": path.name, "title": title})
    return samples


def _result_payload(result: AnalysisResult) -> dict[str, Any]:
    report = render_markdown(result)
    return {
        "case": {
            "case_id": result.case.case_id,
            "title": result.case.title,
            "source_type": result.case.source_type,
            "sender": result.case.sender,
            "recipient": result.case.recipient,
        },
        "risk_score": result.risk_score,
        "risk_level": result.risk_level,
        "summary": _summary_text(result),
        "findings": [
            {
                "title": item.title,
                "severity": item.severity,
                "score": item.score,
                "description": item.description,
                "evidence_ids": item.evidence_ids,
                "recommendation": item.recommendation,
            }
            for item in result.findings
        ],
        "evidence": [
            {"evidence_id": item.evidence_id, "source": item.source, "content": item.content}
            for item in result.evidence
        ],
        "iocs": [
            {"kind": item.kind, "value": item.value, "source": item.source}
            for item in result.iocs
        ],
        "review_questions": result.review_questions,
        "report_markdown": report,
    }


def _summary_text(result: AnalysisResult) -> str:
    if result.risk_level == "高危":
        return "建议立即转交安服人员或 IT 运维复核，暂停相关付款、登录或扫码操作。"
    if result.risk_level == "中危":
        return "建议先进行带外确认和 IOC 复核，再决定是否封禁或升级处置。"
    if result.risk_level == "低危":
        return "发现少量可疑特征，建议结合业务上下文人工确认。"
    return "暂未发现明显高风险特征，仍建议保留原始证据。"


def web_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the SecLens-MSP local web app")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8501)
    return parser


INDEX_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SecLens-MSP</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f5f7fb;
      --panel: #ffffff;
      --panel-soft: #f0f4f8;
      --line: #d8e0ea;
      --text: #172033;
      --muted: #61708a;
      --primary: #0f6b68;
      --primary-dark: #0a504e;
      --danger: #b42318;
      --warning: #b54708;
      --ok: #067647;
      --shadow: 0 10px 28px rgba(23, 32, 51, 0.08);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
      font-size: 14px;
      line-height: 1.55;
    }
    .app-shell {
      min-height: 100vh;
      display: grid;
      grid-template-columns: 380px 1fr;
    }
    aside {
      border-right: 1px solid var(--line);
      background: #ffffff;
      padding: 22px;
      position: sticky;
      top: 0;
      height: 100vh;
      overflow: auto;
    }
    main {
      padding: 22px;
      overflow: auto;
    }
    h1, h2, h3 { margin: 0; letter-spacing: 0; }
    h1 { font-size: 24px; }
    h2 { font-size: 18px; margin-bottom: 12px; }
    h3 { font-size: 15px; margin-bottom: 8px; }
    .subtitle { color: var(--muted); margin: 6px 0 18px; }
    .section {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      margin-bottom: 16px;
      box-shadow: var(--shadow);
    }
    label {
      display: block;
      font-weight: 600;
      margin: 12px 0 6px;
    }
    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 9px 10px;
      font: inherit;
      color: var(--text);
      background: #fff;
    }
    textarea { min-height: 90px; resize: vertical; }
    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    button {
      border: 0;
      border-radius: 6px;
      padding: 10px 13px;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
      background: var(--primary);
      color: #fff;
    }
    button:hover { background: var(--primary-dark); }
    button.secondary {
      background: #e7edf4;
      color: var(--text);
    }
    button.secondary:hover { background: #dbe4ee; }
    .actions {
      display: flex;
      gap: 10px;
      margin-top: 14px;
      flex-wrap: wrap;
    }
    .sample-list {
      display: grid;
      gap: 8px;
    }
    .sample-list button {
      text-align: left;
      background: var(--panel-soft);
      color: var(--text);
      font-weight: 600;
    }
    .file-zone {
      border: 1px dashed #9fb0c5;
      background: #f8fafc;
      padding: 12px;
      border-radius: 8px;
    }
    .result-grid {
      display: grid;
      grid-template-columns: minmax(260px, 360px) 1fr;
      gap: 16px;
      align-items: start;
    }
    .risk-card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
      box-shadow: var(--shadow);
    }
    .risk-value {
      font-size: 36px;
      font-weight: 800;
      margin: 8px 0 2px;
    }
    .risk-badge {
      display: inline-flex;
      align-items: center;
      border-radius: 999px;
      padding: 4px 10px;
      font-weight: 700;
      color: #fff;
      background: var(--muted);
    }
    .risk-high { background: var(--danger); }
    .risk-medium { background: var(--warning); }
    .risk-low { background: #3464c4; }
    .risk-info { background: var(--ok); }
    .tabs {
      display: flex;
      gap: 8px;
      margin-bottom: 12px;
      border-bottom: 1px solid var(--line);
      padding-bottom: 8px;
    }
    .tab {
      background: transparent;
      color: var(--muted);
      padding: 8px 10px;
      font-weight: 700;
    }
    .tab.active {
      color: #fff;
      background: var(--primary);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
    }
    th, td {
      border-bottom: 1px solid var(--line);
      padding: 9px 10px;
      vertical-align: top;
      text-align: left;
    }
    th { background: #eef4f7; }
    tr:last-child td { border-bottom: 0; }
    .finding {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 13px;
      margin-bottom: 10px;
      background: #fff;
    }
    .muted { color: var(--muted); }
    .hidden { display: none !important; }
    pre {
      white-space: pre-wrap;
      word-break: break-word;
      background: #101828;
      color: #f8fafc;
      border-radius: 8px;
      padding: 14px;
      overflow: auto;
      max-height: 70vh;
    }
    .empty-state {
      min-height: calc(100vh - 44px);
      display: grid;
      place-items: center;
      border: 1px dashed var(--line);
      border-radius: 8px;
      color: var(--muted);
      background: #fff;
      text-align: center;
      padding: 24px;
    }
    @media (max-width: 980px) {
      .app-shell { grid-template-columns: 1fr; }
      aside { position: static; height: auto; }
      .result-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="app-shell">
    <aside>
      <h1>SecLens-MSP</h1>
      <p class="subtitle">中小企业安全外包场景的钓鱼与诈骗事件初筛工具</p>

      <div class="section">
        <h2>证据录入</h2>
        <div class="row">
          <div>
            <label for="caseId">案例编号</label>
            <input id="caseId" value="WEB-CASE-001">
          </div>
          <div>
            <label for="sourceType">输入类型</label>
            <select id="sourceType">
              <option value="email">可疑邮件</option>
              <option value="screenshot_qr">截图/二维码</option>
              <option value="chat">聊天记录</option>
              <option value="text">文本证据</option>
            </select>
          </div>
        </div>
        <label for="title">事件标题</label>
        <input id="title" value="可疑钓鱼/诈骗事件">
        <div class="row">
          <div>
            <label for="sender">来源/发件人</label>
            <input id="sender" placeholder="finance@example.test">
          </div>
          <div>
            <label for="recipient">接收方</label>
            <input id="recipient" placeholder="employee@example.test">
          </div>
        </div>
        <label for="urls">URL 或二维码解析结果</label>
        <textarea id="urls" placeholder="每行一个 URL，支持 hxxp:// 脱敏写法"></textarea>
        <label for="text">邮件正文/聊天记录/说明文本</label>
        <textarea id="text" placeholder="粘贴可疑邮件正文、聊天记录或用户上报描述"></textarea>
        <label for="screenshotText">截图 OCR 文本</label>
        <textarea id="screenshotText" placeholder="如果是截图或二维码海报，可粘贴 OCR 识别出的文字"></textarea>
        <label for="attachmentNames">附件名称</label>
        <textarea id="attachmentNames" placeholder="每行一个附件名，例如 invoice_update.docx"></textarea>
        <label for="notes">备注</label>
        <textarea id="notes" placeholder="上报人、业务背景、是否已点击链接等"></textarea>
        <div class="actions">
          <button id="analyzeBtn">开始研判</button>
          <button class="secondary" id="clearBtn">清空</button>
        </div>
      </div>

      <div class="section file-zone">
        <h2>导入文件</h2>
        <p class="muted">支持 JSON、TXT、EML。图片可先 OCR 后把文字填入上方。</p>
        <input type="file" id="caseFile" accept=".json,.txt,.eml,.md,.log">
      </div>

      <div class="section">
        <h2>演示样例</h2>
        <div id="sampleList" class="sample-list"></div>
      </div>
    </aside>

    <main>
      <div id="emptyState" class="empty-state">
        <div>
          <h2>录入证据后点击“开始研判”</h2>
          <p>系统会输出风险等级、关键发现、IOC、证据链、处置建议和可下载报告。</p>
        </div>
      </div>

      <div id="resultArea" class="hidden">
        <div class="result-grid">
          <section class="risk-card">
            <h2>风险概览</h2>
            <span id="riskBadge" class="risk-badge">信息</span>
            <div id="riskScore" class="risk-value">0/100</div>
            <p id="riskSummary" class="muted"></p>
            <div class="actions">
              <button id="downloadBtn">下载报告</button>
              <button class="secondary" id="copyBtn">复制报告</button>
            </div>
          </section>

          <section class="section">
            <div class="tabs">
              <button class="tab active" data-tab="findings">关键发现</button>
              <button class="tab" data-tab="iocs">IOC</button>
              <button class="tab" data-tab="evidence">证据链</button>
              <button class="tab" data-tab="report">报告</button>
            </div>
            <div id="tabFindings"></div>
            <div id="tabIocs" class="hidden"></div>
            <div id="tabEvidence" class="hidden"></div>
            <div id="tabReport" class="hidden"></div>
          </section>
        </div>
      </div>
    </main>
  </div>

  <script>
    const $ = (id) => document.getElementById(id);
    let lastReport = "";

    function formPayload() {
      return {
        case_id: $("caseId").value.trim(),
        title: $("title").value.trim(),
        source_type: $("sourceType").value,
        sender: $("sender").value.trim(),
        recipient: $("recipient").value.trim(),
        urls: lines($("urls").value),
        text: $("text").value,
        screenshot_text: $("screenshotText").value,
        attachment_names: lines($("attachmentNames").value),
        notes: $("notes").value
      };
    }

    function lines(value) {
      return value.split(/\r?\n|,/).map(v => v.trim()).filter(Boolean);
    }

    function fillForm(data) {
      $("caseId").value = data.case_id || "WEB-CASE-001";
      $("title").value = data.title || "可疑钓鱼/诈骗事件";
      $("sourceType").value = data.source_type || "text";
      $("sender").value = data.sender || "";
      $("recipient").value = data.recipient || "";
      $("urls").value = Array.isArray(data.urls) ? data.urls.join("\n") : (data.urls || "");
      $("text").value = data.text || "";
      $("screenshotText").value = data.screenshot_text || "";
      $("attachmentNames").value = Array.isArray(data.attachment_names) ? data.attachment_names.join("\n") : "";
      $("notes").value = data.notes || "";
    }

    async function analyze() {
      $("analyzeBtn").disabled = true;
      $("analyzeBtn").textContent = "研判中...";
      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(formPayload())
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "分析失败");
        renderResult(data);
      } catch (err) {
        alert(err.message);
      } finally {
        $("analyzeBtn").disabled = false;
        $("analyzeBtn").textContent = "开始研判";
      }
    }

    function renderResult(data) {
      lastReport = data.report_markdown || "";
      $("emptyState").classList.add("hidden");
      $("resultArea").classList.remove("hidden");
      $("riskBadge").textContent = data.risk_level;
      $("riskBadge").className = "risk-badge " + riskClass(data.risk_level);
      $("riskScore").textContent = `${data.risk_score}/100`;
      $("riskSummary").textContent = data.summary || "";

      $("tabFindings").innerHTML = data.findings.length ? data.findings.map(f => `
        <article class="finding">
          <h3>${escapeHtml(f.title)}</h3>
          <p class="muted">严重性：${escapeHtml(f.severity)} | 分值：${f.score} | 证据：${(f.evidence_ids || []).map(escapeHtml).join(", ") || "无"}</p>
          <p>${escapeHtml(f.description)}</p>
          <p><strong>建议：</strong>${escapeHtml(f.recommendation)}</p>
        </article>
      `).join("") : "<p class='muted'>未发现明显高风险特征。</p>";

      $("tabIocs").innerHTML = table(["类型", "值", "来源"], data.iocs.map(i => [i.kind, i.value, i.source]));
      $("tabEvidence").innerHTML = table(["编号", "来源", "内容"], data.evidence.map(e => [e.evidence_id, e.source, e.content]));
      $("tabReport").innerHTML = `<pre>${escapeHtml(lastReport)}</pre>`;
      showTab("findings");
    }

    function riskClass(level) {
      if (level === "高危") return "risk-high";
      if (level === "中危") return "risk-medium";
      if (level === "低危") return "risk-low";
      return "risk-info";
    }

    function table(headers, rows) {
      if (!rows.length) return "<p class='muted'>暂无数据。</p>";
      return `<table><thead><tr>${headers.map(h => `<th>${escapeHtml(h)}</th>`).join("")}</tr></thead><tbody>` +
        rows.map(row => `<tr>${row.map(cell => `<td>${escapeHtml(String(cell || ""))}</td>`).join("")}</tr>`).join("") +
        "</tbody></table>";
    }

    function showTab(name) {
      for (const btn of document.querySelectorAll(".tab")) {
        btn.classList.toggle("active", btn.dataset.tab === name);
      }
      $("tabFindings").classList.toggle("hidden", name !== "findings");
      $("tabIocs").classList.toggle("hidden", name !== "iocs");
      $("tabEvidence").classList.toggle("hidden", name !== "evidence");
      $("tabReport").classList.toggle("hidden", name !== "report");
    }

    function escapeHtml(value) {
      return value.replace(/[&<>"']/g, ch => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
      }[ch]));
    }

    async function loadSamples() {
      const res = await fetch("/api/samples");
      const samples = await res.json();
      $("sampleList").innerHTML = samples.map(s => `<button data-sample="${escapeHtml(s.name)}">${escapeHtml(s.title)}</button>`).join("");
    }

    async function loadSample(name) {
      const res = await fetch(`/api/samples/${encodeURIComponent(name)}`);
      const data = await res.json();
      fillForm(data);
      await analyze();
    }

    $("analyzeBtn").addEventListener("click", analyze);
    $("clearBtn").addEventListener("click", () => fillForm({}));
    $("downloadBtn").addEventListener("click", () => {
      const blob = new Blob([lastReport], {type: "text/markdown;charset=utf-8"});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "seclens-report.md";
      a.click();
      URL.revokeObjectURL(url);
    });
    $("copyBtn").addEventListener("click", async () => {
      await navigator.clipboard.writeText(lastReport);
      $("copyBtn").textContent = "已复制";
      setTimeout(() => $("copyBtn").textContent = "复制报告", 1200);
    });
    $("caseFile").addEventListener("change", async (event) => {
      const file = event.target.files[0];
      if (!file) return;
      const text = await file.text();
      if (file.name.toLowerCase().endsWith(".json")) {
        fillForm(JSON.parse(text));
      } else {
        fillForm({
          case_id: file.name.replace(/\.[^.]+$/, ""),
          title: file.name,
          source_type: file.name.toLowerCase().endsWith(".eml") ? "email" : "text",
          text
        });
      }
    });
    document.addEventListener("click", (event) => {
      const sample = event.target.dataset && event.target.dataset.sample;
      if (sample) loadSample(sample);
    });
    for (const btn of document.querySelectorAll(".tab")) {
      btn.addEventListener("click", () => showTab(btn.dataset.tab));
    }
    loadSamples();
  </script>
</body>
</html>
"""
