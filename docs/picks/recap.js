// Season recap on the Picks page (docs/picks/recap.json, built by picks/pp/recap.py after each Tuesday postmortem).
// Phone first; uses the page's own colors (--acc, --red, --line, --mut, --bd).
(function () {
  const host = document.getElementById("recap");
  if (!host) return;
  const css = `
#recap{margin:10px 0 4px}
#recap>summary{cursor:pointer;list-style:none;padding:6px 0;border-bottom:1px solid var(--line)}
#recap>summary::-webkit-details-marker{display:none}
#recap>summary h2{display:inline;margin:0 8px 0 0}
#recap>summary::before{content:"\\25B8 ";color:var(--acc)}#recap[open]>summary::before{content:"\\25BE "}
.rc-head{margin:10px 0 12px;padding:14px 14px 12px;border-radius:12px;background:var(--bd);border:1px solid var(--line)}
.rc-kicker{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);font-weight:700}
.rc-sent{font-size:16px;line-height:1.35;font-weight:600;margin:4px 0 8px;text-wrap:balance}
.rc-net{display:inline-block;font-variant-numeric:tabular-nums;font-weight:800;font-size:22px;letter-spacing:-.01em}
.rc-net.neg{color:var(--red)}.rc-net.pos{color:var(--acc)}
.rc-netnote{font-size:11px;color:var(--mut);margin-top:2px}
.rc-grid{display:grid;grid-template-columns:1fr;gap:12px}
@media (min-width:760px){.rc-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.rc-pool{border:1px solid var(--line);border-radius:12px;padding:12px;min-width:0;background:var(--bg)}
.rc-pool h3{font-size:14px;margin:0;display:flex;justify-content:space-between;gap:8px;align-items:baseline}
.rc-chip{font-size:10.5px;font-weight:700;padding:2px 7px;border-radius:99px;white-space:nowrap;border:1px solid currentColor}
.rc-chip.alive{color:var(--acc)}.rc-chip.out{color:var(--red)}.rc-chip.play{color:var(--mut)}
.rc-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:10px 0 6px}
.rc-stat{background:var(--bd);border-radius:8px;padding:6px 7px;min-width:0}
.rc-stat b{display:block;font-size:15px;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rc-stat span{font-size:10px;color:var(--mut);display:block;line-height:1.25}
.rc-spark{width:100%;height:auto;display:block;margin:4px 0 2px}
.rc-spark text{font-size:9.5px;fill:var(--mut);font-variant-numeric:tabular-nums}
.rc-cap{font-size:10.5px;color:var(--mut);margin:0 0 6px}
.rc-calls{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}
.rc-calls h4{font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;margin:0 0 4px;color:var(--mut)}
.rc-calls ol{margin:0;padding:0;list-style:none}
.rc-calls li{margin:0 0 6px;font-size:11.5px;line-height:1.3;padding-left:8px;border-left:3px solid var(--line)}
.rc-calls .good li{border-color:var(--acc)}.rc-calls .bad li{border-color:var(--red)}
.rc-calls li small{display:block;color:var(--mut);font-size:10.5px}
.rc-vs{margin-top:8px;font-size:11.5px}
.rc-vs p{margin:0 0 4px}
.rc-bar{display:flex;height:8px;border-radius:99px;overflow:hidden;background:var(--line);margin:4px 0}
.rc-bar i{display:block}
.rc-vs table{font-size:10.5px;margin-top:4px}.rc-vs th,.rc-vs td{padding:2px 3px;width:auto!important}
.rc-foot{font-size:10.5px;color:var(--mut);margin:10px 0 0}
@media (max-width:380px){.rc-calls{grid-template-columns:1fr}}
`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const fmt = (pool, v) => pool === "bto" ? "$" + Math.round(v).toLocaleString() : Math.round(v).toLocaleString();
  const sgnMoney = v => (v < 0 ? "−$" : "+$") + Math.abs(Math.round(v)).toLocaleString();
  const ord = n => n + ((n % 100 >= 11 && n % 100 <= 13) ? "th" : ({1: "st", 2: "nd", 3: "rd"}[n % 10] || "th"));

  function spark(pool, pts, weekly) {
    if (!pts || pts.length < 2) return "";
    const W = 320, H = 92, L = 6, R = 6, T = 14, B = 18;
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = weekly ? Math.max(0, Math.min(...ys) - 3) : Math.min(0, Math.min(...ys)), y1 = Math.max(...ys) || 1;
    const X = w => L + (w - x0) / Math.max(1, x1 - x0) * (W - L - R), Y = v => T + (1 - (v - y0) / (y1 - y0)) * (H - T - B);
    const firm = pts.filter(p => p.length < 3), prov = pts.filter(p => p.length >= 3);
    const path = a => a.map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1)).join(" ");
    let s = `<svg class="rc-spark" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(pool)} week by week">`;
    s += `<line x1="${L}" x2="${W - R}" y1="${Y(y0)}" y2="${Y(y0)}" stroke="var(--line)"/>`;
    s += `<path d="${path(firm)}" fill="none" stroke="var(--acc)" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>`;
    if (prov.length && firm.length) s += `<path d="${path([firm[firm.length - 1], ...prov])}" fill="none" stroke="var(--acc)" stroke-width="2" stroke-dasharray="4 3" opacity=".7"/>`;
    const peak = pts.reduce((a, b) => b[1] > a[1] ? b : a);
    pts.forEach(p => {
      const isP = p.length >= 3, x = X(p[0]), y = Y(p[1]);
      s += `<circle cx="${x}" cy="${y}" r="${p === peak ? 3.6 : 2.4}" fill="${isP ? "var(--bg)" : "var(--acc)"}" stroke="var(--acc)" stroke-width="1.4"><title>Week ${p[0]}: ${fmt(pool, p[1])}${isP ? " (" + p[2] + ")" : ""}</title></circle>`;
      s += `<text x="${x}" y="${H - 4}" text-anchor="${p[0] === x0 ? "start" : p[0] === x1 ? "end" : "middle"}">${p[0] === x0 && !weekly ? "start" : "w" + p[0]}</text>`;
    });
    s += `<text x="${Math.min(Math.max(X(peak[0]), 24), W - 24)}" y="${Y(peak[1]) - 5}" text-anchor="middle" style="fill:var(--fg);font-weight:700">${fmt(pool, peak[1])}</text>`;
    const last = pts[pts.length - 1];
    if (last !== peak) s += `<text x="${Math.min(X(last[0]), W - 22)}" y="${Math.max(Y(last[1]) - 5, 10)}" text-anchor="middle" style="fill:var(--fg)">${fmt(pool, last[1])}</text>`;
    return s + "</svg>";
  }

  function callLi(pool, r) {
    const ats = pool !== "yahoo";
    const m = r.margin == null ? "" : ats ? (r.margin > 0 ? `covered by ${Math.abs(r.margin)}` : r.margin < 0 ? `missed by ${Math.abs(r.margin)}` : "push")
      : (r.margin > 0 ? `won by ${r.margin}` : `lost by ${Math.abs(r.margin)}`);
    const v = ats ? (pool === "bto" ? sgnMoney(r.amount) : (r.amount < 0 ? "−" : "+") + Math.abs(r.amount).toLocaleString() + " pts")
      : `${Math.round(r.chance * 100)}% to win`;
    return `<li><b>${esc(r.pick)}</b> · wk ${r.week}<small>${esc(r.game)} · ${esc(m)} · ${esc(v)}</small></li>`;
  }

  function vsBlock(pool, v) {
    const n = v.better + v.same + v.worse;
    if (!n) return `<div class="rc-vs"><p class="rc-cap">No week yet with both a posted card and your entry.</p></div>`;
    const pc = k => (v[k] / n * 100).toFixed(1) + "%";
    const unit = pool === "bto" ? d => sgnMoney(d) : pool === "cfp" ? d => (d < 0 ? "−" : "+") + Math.abs(d).toLocaleString() + " pts" : d => (d < 0 ? "−" : "+") + Math.abs(d) + " wins";
    const rows = v.weeks.map(w => `<tr><td>wk ${w.week}</td><td>${esc(w.card)}${pool !== "yahoo" ? " " + esc(fmt(pool, w.card_net)) : ""}</td><td>${esc(w.entered)}${pool !== "yahoo" ? " " + esc(fmt(pool, w.entered_net)) : ""}</td><td class="${w.diff > 0 ? "g" : w.diff < 0 ? "r" : ""}">${w.diff ? unit(w.diff) : "same"}</td></tr>`).join("");
    return `<div class="rc-vs"><p><b>Card vs your entry:</b> card better ${v.better} of ${n} week${n > 1 ? "s" : ""}, same ${v.same}, worse ${v.worse} (${unit(v.diff)} total).</p>
      <div class="rc-bar" aria-hidden="true"><i style="width:${pc("better")};background:var(--acc)"></i><i style="width:${pc("same")};background:var(--mut);opacity:.5"></i><i style="width:${pc("worse")};background:var(--red)"></i></div>
      <details><summary class="rc-cap" style="cursor:pointer">Week by week</summary><table><thead><tr><th>Week</th><th>Card</th><th>You</th><th>Card − you</th></tr></thead><tbody>${rows}</tbody></table></details></div>`;
  }

  function poolCard(pool, p) {
    const f = p.finish, mny = p.money, pts = p.series || [];
    const chip = /^Out/.test(f.status) ? ["out", "Out"] : pool === "bto" ? ["alive", "Alive"] : ["play", "Final week left"];
    const last = pts[pts.length - 1], peak = pts.length ? pts.reduce((a, b) => b[1] > a[1] ? b : a) : null;
    const rk = f.rank ? `${ord(f.rank[0])} of ${f.rank[1]}` : "—";
    const rkNote = f.standing && /through Week (\d+)/i.test(f.standing) ? `standing after week ${f.standing.match(/through Week (\d+)/i)[1]}` : f.rank_week ? `standing after week ${f.rank_week}` : "";
    const rkLabel = /^Out/.test(f.status) && rkNote ? rkNote.replace("standing", "best standing,") : rkNote;
    const money = mny.entry == null ? "?" : sgnMoney(mny.net);
    const moneyNote = mny.entry == null ? "entry fee not confirmed" : `$${mny.entry} entry${pool === "bto" ? "; prizes not settled" : mny.won ? "" : ", no prize"}`;
    const lastNote = last && last.length >= 3 ? `<p class="rc-cap">Dashed = provisional: ${esc(last[2])}.</p>` : "";
    return `<section class="rc-pool"><h3>${esc(p.title)} <span class="rc-chip ${chip[0]}">${chip[1]}</span></h3>
      <div class="rc-stats">
        <div class="rc-stat"><b>${rk}</b><span>${esc(rkLabel) || "finish"}</span></div>
        <div class="rc-stat"><b class="${mny.net < 0 ? "r" : ""}">${money}</b><span>${esc(moneyNote)}</span></div>
        <div class="rc-stat"><b>${last ? fmt(pool, last[1]) : "—"}</b><span>${pool === "yahoo" ? "points" : "balance"} now${peak && peak !== last ? `; peak ${fmt(pool, peak[1])} wk ${peak[0]}` : ""}</span></div>
      </div>
      ${pool === "yahoo" ? spark(pool, pts.slice(1).map((p, i) => [p[0], p[1] - pts[i][1]]), true) + `<p class="rc-cap">Points (wins) each week.</p>` : spark(pool, pts)}${lastNote}
      <p class="rc-cap">${esc(f.status)} ${esc(p.ends)}</p>
      <div class="rc-calls"><div class="good"><h4>Best 3 calls</h4><ol>${p.best.map(r => callLi(pool, r)).join("") || "<li>None graded yet</li>"}</ol></div>
        <div class="bad"><h4>Worst 3 calls</h4><ol>${p.worst.map(r => callLi(pool, r)).join("") || "<li>None graded yet</li>"}</ol></div></div>
      ${vsBlock(pool, p.card_vs_entry)}
    </section>`;
  }

  fetch("recap.json", {cache: "no-store"}).then(r => r.ok ? r.json() : null).then(d => {
    if (!d || !d.pools) return;
    const order = ["yahoo", "bto", "cfp"].filter(k => d.pools[k]);
    const net = d.net || 0;
    const wk = d.weeks && d.weeks.length ? `Graded weeks ${d.weeks[0]}-${d.weeks[1]}` : "";
    host.hidden = false;
    host.innerHTML = `<summary><h2>Season recap</h2><span class="dl">${sgnMoney(net)} so far · ${esc(order.length)} pools</span></summary>
      <div class="rc-head"><div class="rc-kicker">${d.year} pools season</div>
        <div class="rc-sent">${esc(d.headline.sentence)}</div>
        <div class="rc-net ${net < 0 ? "neg" : net > 0 ? "pos" : ""}">${sgnMoney(net)}</div>
        <div class="rc-netnote">${esc(d.headline.money)}</div></div>
      <div class="rc-grid">${order.map(k => poolCard(k, d.pools[k])).join("")}</div>
      <p class="rc-foot">${esc(wk)} (tracking started week 8; "start" = before week 8). Best and worst calls are your actual entries: BTO and CFP by money won or lost, Yahoo by how unlikely a hit or how likely a miss was (market chance, weeks 10+). "Card vs your entry" = what the posted card would have scored on the same games. Updates after each Tuesday grading.</p>`;
    // Open by default once the pool season's last Yahoo week is done; before that, the live cards come first.
    if (new Date() >= new Date("2026-12-06T00:00:00-06:00")) host.open = true;
  }).catch(() => {});
})();
