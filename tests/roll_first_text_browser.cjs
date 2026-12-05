// Requires Playwright and a running roll_first_text_provider.
const assert = require("node:assert/strict");
const { chromium } = require(process.env.TRPG_PROBE_PLAYWRIGHT || "playwright");
const base = process.argv[2] || "http://127.0.0.1:18575";
const count = Number(process.argv[3] || 8);
const headers = { Authorization: "Bearer first-text-local-probe", "Content-Type": "application/json" };

async function api(path, body) {
  const response = await fetch(base + path, {
    headers, method: body ? "POST" : "GET", body: body ? JSON.stringify(body) : undefined
  });
  assert.ok(response.ok, response.status + " " + await response.clone().text());
  return response.json();
}

async function send(page, mode, i, context) {
  const marker = "QA_" + mode + "_" + i;
  const conversation = await api("/api/conversations", { title: marker });
  if (mode === "ROLL") {
    const data = await api("/api/gm/workspace/" + conversation.id);
    await api("/api/gm/sessions/" + data.session.id + "/systems/daggerheart/test-bind", {});
  }
  if (mode === "DIRECT" && context) {
    await api("/api/conversations/" + conversation.id + "/messages", { role: "assistant", content: context });
  }
  await page.reload({ waitUntil: "domcontentloaded" });
  const row = page.locator("#convList").getByText(marker, { exact: true });
  await row.click();
  await page.waitForFunction(id => document.body.dataset.conversationId === id, conversation.id);
  if (mode === "DIRECT" && context) await page.locator("#chat .msg.assistant").first().waitFor();
  if (mode !== "DIRECT") {
    await page.waitForFunction(() => document.getElementById("gmDetails").textContent.includes("本地路径："));
  }
  await page.locator("#message").fill("我翻过矮墙。 " + marker);
  await page.evaluate(() => {
    const button = document.getElementById("send");
    window.firstTextProbe = new Promise(resolve => {
      button.addEventListener("click", () => {
        const start = performance.now();
        const observer = new MutationObserver(() => {
          const bubble = document.querySelector("#chat .msg.assistant:last-child .bubble");
          const text = bubble?.innerText.trim();
          if (text && bubble.getClientRects().length) {
            observer.disconnect();
            resolve({ ms: performance.now() - start, text });
          }
        });
        observer.observe(document.getElementById("chat"), { childList: true, subtree: true, characterData: true });
      }, { once: true, capture: true });
    });
  });
  await page.locator("#send").click();
  const result = await page.evaluate(() => Promise.race([
    window.firstTextProbe,
    new Promise((_, reject) => setTimeout(() => reject(new Error("No readable response text")), 10000))
  ]));
  assert.match(result.text, /^你稳住脚步。/);
  await page.waitForFunction(() => !document.getElementById("send").disabled);
  return { marker, ...result, buffered: result.text.includes("矮墙就在眼前") };
}

function percentile(values, p) {
  const sorted = [...values].sort((a, b) => a - b);
  return Number(sorted[Math.ceil(sorted.length * p) - 1].toFixed(1));
}

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.TRPG_PROBE_BROWSER });
  try {
    const rows = [];
    const { text: context } = await api("/_probe/context");
    for (const mode of ["DIRECT", "GM", "ROLL"]) {
      const page = await browser.newPage();
      await page.addInitScript(gm => {
        localStorage.setItem("trpg-agent-local-key", "first-text-local-probe");
        localStorage.setItem("trpg-agent-gm-mode", String(gm));
      }, mode !== "DIRECT");
      await page.goto(base, { waitUntil: "domcontentloaded" });
      const cold = await send(page, mode, 0, context);
      const warm = [];
      for (let i = 1; i <= count; i++) warm.push(await send(page, mode, i, context));
      rows.push({ mode, cold, warm });
      await page.close();
    }
    const observed = await api("/_probe/samples");
    for (const { mode, cold, warm } of rows) {
      const calls = warm.map(row => observed[row.marker]);
      assert.ok(calls.every(sample => sample.model_calls === (mode === "ROLL" ? 2 : 1)));
      assert.ok(calls.every(sample => sample.tool_calls === (mode === "ROLL" ? 1 : 0)));
      assert.ok(calls.every(sample => sample.request_bytes.every(bytes => bytes >= Buffer.byteLength(context))));
      assert.ok(warm.every(row => row.buffered === (mode !== "DIRECT")));
      console.log(JSON.stringify({
        mode, first_ms: Number(cold.ms.toFixed(1)), n: warm.length,
        p50_ms: percentile(warm.map(row => row.ms), 0.5), p95_ms: percentile(warm.map(row => row.ms), 0.95),
        calls: calls[0].model_calls, tool_calls: calls[0].tool_calls,
        request_bytes: calls[Math.floor(calls.length / 2)].request_bytes,
        receipt_bytes: calls.find(row => row.receipt_bytes)?.receipt_bytes,
        first_render_buffered: warm[0].buffered
      }));
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
