import { api, badge, esc, mountShell } from "../api.js";

function batReconcile(核对) {
  if (!核对) return "<p>暂无批条数核对</p>";
  const 灯 = 核对.实计灯 === "绿" ? "ok" : "bad";
  const 明细 = (核对.明细 || []).map((b) => `
    <tr class="${b.少计 ? "row-bad" : ""}">
      <td>${esc(b.编号)}</td>
      <td>${esc(b.走廊编号)}</td>
      <td>${esc(b.夹具名)}</td>
      <td>${esc(b.条数)}</td>
      <td>${esc(b.实计)}</td>
      <td>${b.少计 ? `<span class="badge bad">少计 ${esc(b.差额)}</span>` : "0"}</td>
    </tr>`).join("") || "<tr><td colspan=6>暂无</td></tr>";
  return `
    <p>实计灯 <span class="badge ${灯}">${esc(核对.实计灯)}</span>
      　少计批 ${esc(核对.少计批)} / 共 ${esc(核对.批合计)}
      　账面条数合计 ${esc(核对.账面合计)} · 收据实计 ${esc(核对.收据合计)}</p>
    <table><thead><tr><th>批号</th><th>走廊</th><th>夹具</th><th>账面条数</th><th>收据实计</th><th>差额</th></tr></thead>
    <tbody>${明细}</tbody></table>`;
}

async function main() {
  await mountShell("总览");
  const box = document.getElementById("main");
  const data = await api("/api/overview");
  const g = data.概览;
  const cards = Object.entries(g).map(([k, v]) => `<div class="card"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div></div>`).join("");
  const rows = (data.走廊水位 || []).map((r) => `
    <tr>
      <td>${esc(r.编号)}</td>
      <td>${esc(r.名称)}</td>
      <td>${badge(r.状态, window.__状态色)}</td>
      <td>${esc(r.锁定数)}</td>
      <td>${esc(r.锁定金额)}</td>
      <td>${esc(r.铸入数)}</td>
    </tr>`).join("");
  box.innerHTML = `
    <div class="panel"><h2>水位卡片</h2><div class="grid">${cards}</div></div>
    <div class="panel"><h2>装载批条数核对</h2>${batReconcile(data.批条数核对)}</div>
    <div class="panel"><h2>走廊水位</h2>
      <table><thead><tr><th>编号</th><th>名称</th><th>状态</th><th>锁定数</th><th>锁定金额</th><th>铸入数</th></tr></thead>
      <tbody>${rows || "<tr><td colspan=6>暂无</td></tr>"}</tbody></table>
    </div>`;
}
main().catch((e) => { document.getElementById("main").textContent = e.message; });
