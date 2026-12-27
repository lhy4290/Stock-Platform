const TEXT = {
  en: {
    other: "中文", lang: "en",
    days: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    shortDay: d => d.slice(0, 3),
    months: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    date: (m, d) => `${TEXT.en.months[m - 1]} ${d}`,
    hour: h => h === 0 ? "midnight" : h === 12 ? "noon" : `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`,
    simulated: "Simulated data", clockLabel: "Time during the weekend", gridLabel: "Pick a stock and a weekend",
    moment: (day, hour, t, p) => `${day}, ${hour}. ${t} is closed, but its token trades at ${p}.`,
    chart: (t, day, close, open) => `${t} token price while the market was closed. ${day} close ${close}, next open ${open}.`,
    close: (day, p) => `${day} close ${p}`,
    open: (day, p, small) => `${small ? "Open" : day + " open"} ${p}`,
    tile: (t, a, b, g) => `${t}, ${a} to ${b}: opened ${g}`,
    owe: (debt, n, t) => `You owe ${debt} on ${n} ${t} token${n > 1 ? "s" : ""}. `,
    past: "You are already past the liquidation line.",
    risk: "The oracle says you’re safe, but the next open would likely liquidate you.",
    tight: "You should make it through the next open, but a bad one would liquidate you.",
    safe: "You make it through the next open, even at the low end.",
    line: p => `Liquidated below ${p}`, oracle: p => `Oracle, stuck at ${p}`,
    handle: "Token move since the last close", token: "Token now", predicted: "Predicted open",
    health: (lo, or) => `health factor at the predicted open. ${lo} at the low end, ${or} on the oracle. Below 1 is liquidation.`,
    collateral: "Collateral", loan: "Loan", threshold: "Liquidation threshold",
    tokens: n => `${n} token${n > 1 ? "s" : ""}`, repay: p => `Repay ${p} to clear the low end`,
    recordTitle: "If you had to guess Monday’s open, the token price alone came closest.",
    methods: {}, exact: "exact", off: v => `${v}% off`,
    dot: (t, d, e) => `${t}, ${d}: ${e}% off`,
    capture: (w, n, c) => `Each dot is one stock over one of the last ${w} weekends, which the models never saw. The line marks the average miss. Across all ${n} cases, the token had typically made ${c}% of the move before the bell.`,
    foot: "Token prices are rescaled to the last stock close. The loan is hypothetical. Prices from GeckoTerminal (Solana) and Yahoo Finance. Class project, not investment advice.",
  },
  zh: {
    other: "English", lang: "zh-Hant",
    days: ["週日", "週一", "週二", "週三", "週四", "週五", "週六"],
    shortDay: d => d,
    months: Array.from({ length: 12 }, (_, m) => `${m + 1} 月`),
    date: (m, d) => `${m}/${d}`,
    hour: h => h === 0 ? "午夜" : h === 12 ? "中午" : `${h < 12 ? "上午" : "下午"} ${h % 12} 點`,
    simulated: "模擬資料", clockLabel: "週末期間的時間", gridLabel: "選一檔股票和一個週末",
    moment: (day, hour, t, p) => `${day}${hour}，${t} 還沒開盤，但代幣已經在 ${p} 交易。`,
    chart: (t, day, close, open) => `${t} 休市期間的代幣價格。${day}收盤 ${close}，下次開盤 ${open}。`,
    close: (day, p) => `${day}收盤 ${p}`,
    open: (day, p, small) => `${small ? "開盤" : day + "開盤"} ${p}`,
    tile: (t, a, b, g) => `${t}，${a} 到 ${b}：開盤跳空 ${g}`,
    owe: (debt, n, t) => `你抵押 ${n} 顆 ${t} 代幣，借了 ${debt}。\n`,
    past: "現在就已經跌破清算線了。",
    risk: "預言機顯示安全，但下次開盤你很可能會被清算。",
    tight: "下次開盤應該撐得住，但如果開得差，還是會被清算。",
    safe: "就算開在預測下緣，你也撐得過下次開盤。",
    line: p => `低於 ${p} 就會被清算`, oracle: p => `預言機停在 ${p}`,
    handle: "代幣從上次收盤到現在的漲跌", token: "代幣現價", predicted: "預測開盤",
    health: (lo, or) => `預測開盤時的健康係數。預測下緣是 ${lo}，預言機看到的是 ${or}。低於 1 就會被清算。`,
    collateral: "抵押品", loan: "借款", threshold: "清算門檻",
    tokens: n => `${n} 顆`, repay: p => `還 ${p}，開在下緣也不會被清算`,
    recordTitle: "如果要你猜週一開盤價，直接看代幣價格最準。",
    methods: { "Token price": "代幣價格", "Linear regression": "線性回歸", "Random forest": "隨機森林", "Friday close": "週五收盤價" },
    exact: "完全命中", off: v => `差 ${v}%`,
    dot: (t, d, e) => `${t}，${d}：差 ${e}%`,
    capture: (w, n, c) => `每個點是一檔股票的一個週末，取自最後 ${w} 個週末，模型訓練時沒看過。直線是平均誤差。在全部 ${n} 筆裡，代幣在開盤前通常已經反映了 ${c}% 的跳空。`,
    foot: "代幣價格已換算成上次收盤的股價水準。借款是假設情境。價格來自 GeckoTerminal（Solana）和 Yahoo Finance。課堂專題，不構成投資建議。",
  },
};
let T = TEXT.en;
const usd = (v, d = 2) => "$" + v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (v, d = 2) => (v < 0 ? "−" : "+") + Math.abs(v * 100).toFixed(d) + "%";
const day = s => { const [, m, d] = s.split("-"); return T.date(+m, +d); };
const weekday = ms => T.days[new Date(ms).getUTCDay()];
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

export default function mount({ data, parentElement: root }) {
  if (root.querySelector(".app").dataset.ready) return;
  root.querySelector(".app").dataset.ready = "1";
  const $ = id => root.getElementById(id);
  const D = data, L = D.loan;

  const s = { i: D.cases.findIndex(c => c.ticker === L.ticker && c.fri === L.fri) };
  if (s.i < 0) s.i = 0;
  const now = () => D.cases[s.i];

  function pick(i) {
    s.i = i;
    const c = now(), slide = c.ticker === L.ticker && c.fri === L.fri;
    s.t = c.path.length - 1;
    s.ret = c.ret;
    s.qty = L.qty; s.lt = L.lt;
    s.debt = slide ? L.debt : Math.round(c.close * L.qty * 0.7 / 10) * 10;
  }
  const select = i => { pick(i); draw(); };

  // ---------- Weekend ----------
  function drawReplay() {
    const c = now(), P = c.path, W = $("replay").clientWidth, H = 290, small = W < 600, right = small ? 158 : 230, X1 = W - right;
    const t0 = P[0][0], span = P[P.length - 1][0] - t0 || 1;
    const all = P.map(p => p[1]).concat(c.open), lo = Math.min(...all), hi = Math.max(...all), top = 30, bot = H - 56;
    const x = t => 5 + (t - t0) / span * (X1 - 10), y = v => bot - (v - lo) / (hi - lo || 1) * (bot - top);
    const [t, v] = P[s.t], when = new Date(t), h = when.getUTCHours();
    $("moment").textContent = T.moment(weekday(t), T.hour(h), c.ticker, usd(v));

    let days = "";
    for (let d = Math.ceil(t0 / 864e5) * 864e5; d < t0 + span; d += 864e5)
      if (x(d) < X1 - 24) days += `<text x="${x(d)}" y="${H - 4}">${T.shortDay(weekday(d))}</text>`;
    const line = a => a.map((p, k) => (k ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1)).join("");
    const yc = y(c.close), yo = y(c.open), gx = X1 + 22, up = c.open > c.close;
    const mid = clamp((yc + yo) / 2, top + 24, bot - 24);
    $("replay").innerHTML = `<svg height="${H}" role="img" aria-label="${T.chart(c.ticker, weekday(t0), usd(c.close), usd(c.open))}">
      <line x1="5" x2="${gx + 5}" y1="${yc}" y2="${yc}" stroke="var(--mute)" stroke-dasharray="3 5"/>
      <path d="${line(P.slice(s.t))}" fill="none" stroke="var(--line)" stroke-width="2"/>
      <path d="${line(P.slice(0, s.t + 1))}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round"/>
      <circle cx="${x(t)}" cy="${y(v)}" r="5" fill="var(--ink)"/>
      <text x="5" y="${up ? yc + 24 : yc - (Math.max(...P.slice(0, 14).map(p => p[1])) > c.close ? yc - y(Math.max(...P.slice(0, 14).map(p => p[1]))) : 0) - 12}">${T.close(weekday(t0), usd(c.close))}</text>
      <line x1="${gx}" x2="${gx}" y1="${yc}" y2="${yo}" stroke="var(--hot)" stroke-width="7"/>
      <text class="big" x="${gx + 18}" y="${mid + 8}" style="font-size:${small ? 31 : 46}px">${pct(c.gap)}</text>
      <text class="ink" x="${gx + 20}" y="${mid + 32}">${T.open(weekday(c.openMs), usd(c.open), small)}</text>
      ${days}</svg>`;
    const k = $("clock"); k.max = P.length - 1; k.value = s.t; k.style.width = X1 + "px";
  }

  const fridays = [...new Set(D.cases.map(c => c.fri))].sort();
  function buildGrid() {
    const g = $("grid"); g.style.setProperty("--n", fridays.length);
    const biggest = Math.max(...D.cases.map(c => Math.abs(c.gap)));
    let html = "<span></span>", seen = "";
    for (const f of fridays) { const m = T.months[f.slice(5, 7) - 1]; html += `<span>${m === seen ? "" : m}</span>`; seen = m; }
    for (const t of D.tickers) {
      html += `<span class="stock">${t}</span>`;
      for (const f of fridays) {
        const i = D.cases.findIndex(c => c.ticker === t && c.fri === f), c = D.cases[i];
        if (!c) { html += "<span></span>"; continue; }
        const h = Math.max(1, Math.sqrt(Math.abs(c.gap) / biggest) * 17);
        const tip = T.tile(t, day(c.fri), day(c.mon), pct(c.gap));
        html += `<button class="tile" data-i="${i}" data-tip="${tip}" aria-label="${tip}"><i style="height:${h}px;${c.gap > 0 ? "bottom" : "top"}:50%"></i></button>`;
      }
    }
    g.innerHTML = html;
    g.onclick = e => { const b = e.target.closest(".tile"); if (b) select(+b.dataset.i); };
    g.onkeydown = e => {
      const step = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
      if (!step) return;
      e.preventDefault();
      let r = D.tickers.indexOf(now().ticker) + step[0], f = fridays.indexOf(now().fri) + step[1], i;
      while (D.tickers[r] && fridays[f] && (i = D.cases.findIndex(c => c.ticker === D.tickers[r] && c.fri === fridays[f])) < 0) { r += step[0]; f += step[1]; }
      if (i >= 0) { select(i); g.querySelector(`[data-i="${i}"]`).focus(); }
    };
  }

  // ---------- Loan ----------
  function position() {
    const c = now(), m = D.model, mid = m.a + m.b * s.ret, at = g => c.close * (1 + g);
    const p = { mid: at(mid), lo: at(mid - 1.96 * m.sd), hi: at(mid + 1.96 * m.sd) };
    const hf = price => s.debt > 0 ? s.qty * price * s.lt / s.debt : Infinity;
    return { ...p, line: s.debt / (s.qty * s.lt), frozen: hf(c.close), hfMid: hf(p.mid), hfLo: hf(p.lo), repay: Math.ceil(s.debt - s.qty * p.lo * s.lt) };
  }
  function drawLoan() {
    const c = now(), p = position(), W = $("fall").clientWidth, H = 400;
    const reach = Math.max(.15, Math.ceil(Math.abs(c.ret) * 20 + 1) / 20), hiV = c.close * (1 + reach), loV = c.close * (1 - reach);
    const y = v => clamp(12 + (hiV - v) / (hiV - loV) * (H - 50), 0, H - 30), xt = W * .52, xm = W * .82;
    const tokenPrice = c.close * (1 + s.ret), risk = p.hfMid < 1, tone = risk ? "var(--hot)" : "var(--ink)", yl = y(p.line);
    const f2 = v => Number.isFinite(v) ? v.toFixed(2) : "∞";
    const owe = T.owe(usd(s.debt, 0), s.qty, c.ticker);
    $("verdict").textContent = owe + (p.frozen < 1 ? T.past
      : risk ? T.risk
      : p.hfLo < 1 ? T.tight
      : T.safe);

    const yT = y(tokenPrice), yC = y(c.close), yM = y(p.mid);
    $("fall").innerHTML = `<svg height="${H}">
      <rect x="0" y="${yl}" width="${W}" height="${Math.max(0, H - 30 - yl)}" fill="var(--zone)"/>
      <text x="12" y="${clamp(yl + 24, 20, H - 38)}">${T.line(usd(p.line))}</text>
      <line x1="0" x2="${xm - 8}" y1="${yC}" y2="${yC}" stroke="var(--mute)" stroke-dasharray="3 5"/>
      <text x="12" y="${yC - 11}">${T.oracle(usd(c.close))}</text>
      <path d="M6 ${yC}L${xt} ${yT}" stroke="var(--ink)" stroke-width="2"/>
      <path d="M${xt} ${yT}L${xm} ${y(p.hi)}V${y(p.lo)}Z" fill="var(--line)"/>
      <line x1="${xm}" x2="${xm}" y1="${y(p.hi)}" y2="${y(p.lo)}" stroke="${tone}" stroke-width="7"/>
      <text class="ink" x="${xm + 14}" y="${yM + 5}">${usd(p.mid)}</text>
      <circle cx="6" cy="${yC}" r="5" fill="var(--ink)"/>
      <g id="handle" tabindex="0" role="slider" aria-label="${T.handle}" aria-valuemin="${-reach * 100}" aria-valuemax="${reach * 100}" aria-valuenow="${(s.ret * 100).toFixed(2)}" aria-valuetext="${pct(s.ret)}">
        <rect x="${xt - 34}" y="${yT - 30}" width="68" height="60" fill="transparent"/>
        <rect x="${xt - 15}" y="${yT - 5}" width="30" height="10" rx="2" fill="var(--ink)"/>
        <path d="M${xt - 5} ${yT - 11}l5 -6l5 6M${xt - 5} ${yT + 11}l5 6l5 -6" fill="none" stroke="var(--ink)" stroke-width="2"/>
      </g>
      <text class="ink" x="${xt}" y="${yT + (s.ret > 0 ? -27 : 36)}" text-anchor="middle">${pct(s.ret)}</text>
      <text x="0" y="${H - 6}">${weekday(c.path[0][0])}</text><text x="${xt}" y="${H - 6}" text-anchor="middle">${T.token}</text><text x="${xm}" y="${H - 6}" text-anchor="middle">${T.predicted}</text></svg>`;

    const el = $("handle"), svg = el.ownerSVGElement;
    const set = r => { s.ret = clamp(r, -reach, reach); drawLoan(); };
    el.onpointerdown = e => {
      e.preventDefault();
      const box = $("fall"), grab = e.clientY - (box.getBoundingClientRect().top + yT);
      const move = ev => set((hiV - (ev.clientY - grab - box.getBoundingClientRect().top - 12) / (H - 50) * (hiV - loV)) / c.close - 1);
      const stop = () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", stop); window.removeEventListener("pointercancel", stop); };
      window.addEventListener("pointermove", move); window.addEventListener("pointerup", stop); window.addEventListener("pointercancel", stop);
    };
    svg.onkeydown = e => {
      const d = { ArrowUp: .001, ArrowRight: .001, ArrowDown: -.001, ArrowLeft: -.001 }[e.key];
      if (d) { e.preventDefault(); set(s.ret + d); $("handle").focus(); }
    };

    root.querySelector(".health").classList.toggle("risk", risk);
    $("hf").textContent = f2(p.hfMid);
    $("hfNote").textContent = T.health(f2(p.hfLo), f2(p.frozen));
    $("qtyOut").textContent = T.tokens(s.qty); $("debtOut").textContent = usd(s.debt, 0); $("ltOut").textContent = Math.round(s.lt * 100) + "%";
    $("debt").max = Math.ceil(c.close * s.qty / 10) * 10; $("debt").value = s.debt; $("lt").value = s.lt;
    root.querySelectorAll(".tokens button").forEach((b, k) => { b.className = k < s.qty ? "on" : ""; b.setAttribute("aria-pressed", k + 1 === s.qty); b.setAttribute("aria-label", T.tokens(k + 1)); });
    const r = $("repay"); r.hidden = !(p.repay > 0); r.textContent = T.repay(usd(p.repay, 0));
  }

  // ---------- Track record ----------
  function drawRecord() {
    const W = $("misses").clientWidth, row = 78, left = Math.min(150, W * .3), R = W - 100, H = row * D.methods.length + 34;
    const max = Math.max(...D.methods.flatMap(m => m.errors)), x = v => left + Math.sqrt(v / max) * (R - left);
    const ticks = (W < 600 ? [0, .05, .3] : [0, .01, .05, .1, .2, .3]).filter(v => v <= max).map(v =>
      `<line x1="${x(v)}" x2="${x(v)}" y1="8" y2="${H - 28}" stroke="var(--zone)"/><text x="${x(v)}" y="${H - 6}" text-anchor="middle">${v ? T.off(v * 100) : T.exact}</text>`).join("");
    $("misses").innerHTML = `<svg height="${H}">${ticks}${D.methods.map((m, r) => {
      const y = r * row + 44, hot = r === 0;
      return `<text class="ink" x="0" y="${y + 5}">${T.methods[m.name] || m.name}</text>` + m.errors.map((e, k) => {
        const c = D.cases[D.testIndex[k]];
        return `<circle cx="${x(e)}" cy="${y + (k % 5 - 2) * 6}" r="5" data-k="${k}" data-i="${D.testIndex[k]}" data-tip="${T.dot(c.ticker, day(c.fri), (e * 100).toFixed(2))}" fill="${hot ? "var(--hot)" : "var(--mute)"}" fill-opacity="${hot ? .85 : .5}"/>`;
      }).join("") + `<line x1="${x(m.mae)}" x2="${x(m.mae)}" y1="${y - 24}" y2="${y + 24}" stroke="var(--ink)" stroke-width="2"/>
        <text x="${W}" y="${y + (hot ? 12 : 6)}" text-anchor="end" class="${hot ? "big" : "ink"}" style="font-size:${hot ? 38 : 18}px">${(m.mae * 100).toFixed(2)}%</text>`;
    }).join("")}</svg>`;
    $("capture").textContent = T.capture(new Set(D.testIndex.map(i => D.cases[i].fri)).size, D.cases.length, (D.capture * 100).toFixed(1));
  }

  // ---------- Shared ----------
  function draw() {
    root.querySelectorAll(".tile").forEach(b => { const on = +b.dataset.i === s.i; b.setAttribute("aria-pressed", on); b.tabIndex = on ? 0 : -1; });
    const picked = root.querySelector(".tile[aria-pressed=true]"), box = root.querySelector(".picker");
    if (box.scrollWidth > box.clientWidth) box.scrollLeft = picked.offsetLeft - box.clientWidth / 2;
    drawReplay();
    drawLoan();
  }
  $("clock").oninput = e => { s.t = +e.target.value; drawReplay(); };
  $("tokens").innerHTML = Array.from({ length: 20 }, (_, k) => `<button></button>`).join("");
  [...$("tokens").children].forEach((b, k) => b.onclick = () => { s.qty = k + 1; s.debt = Math.min(s.debt, Math.ceil(now().close * s.qty / 10) * 10); drawLoan(); });
  $("debt").oninput = e => { s.debt = +e.target.value; drawLoan(); };
  $("lt").oninput = e => { s.lt = +e.target.value; drawLoan(); };
  $("repay").onclick = () => { s.debt -= position().repay; drawLoan(); };
  $("misses").onclick = e => { if (e.target.dataset.i) { select(+e.target.dataset.i); $("weekend").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); } };

  const app = root.querySelector(".app"), tip = $("tip");
  app.addEventListener("pointerover", e => {
    const el = e.target.closest("[data-tip]");
    tip.hidden = !el;
    root.querySelectorAll("#misses circle").forEach(c => c.classList.toggle("same", !!el && el.dataset.k !== undefined && c.dataset.k === el.dataset.k));
    if (!el) return;
    const a = app.getBoundingClientRect(), b = el.getBoundingClientRect();
    tip.textContent = el.dataset.tip;
    tip.style.left = clamp(b.left + b.width / 2 - a.left, 130, a.width - 130) + "px"; tip.style.top = b.top - a.top - 7 + "px";
  });

  $("simulated").hidden = !D.simulated;
  function speak(lang) {
    T = TEXT[lang];
    app.lang = T.lang;
    root.querySelectorAll("[data-t]").forEach(el => { el.textContent = T[el.dataset.t]; });
    root.querySelectorAll("[data-label]").forEach(el => el.setAttribute("aria-label", T[el.dataset.label]));
    $("lang").textContent = T.other; $("lang").lang = lang === "en" ? "zh-Hant" : "en";
    buildGrid(); draw(); drawRecord();
  }
  $("lang").onclick = () => {
    const next = T === TEXT.en ? "zh" : "en";
    speak(next);
    try { localStorage.setItem("demo-lang", next); } catch { /* 瀏覽器不允許儲存時，只在這次有效 */ }
  };
  let saved = "en";
  try { if (localStorage.getItem("demo-lang") === "zh") saved = "zh"; } catch { /* 同上 */ }
  pick(s.i);
  speak(saved);
  let w = app.clientWidth;
  const ro = new ResizeObserver(() => { if (app.clientWidth !== w) { w = app.clientWidth; draw(); drawRecord(); } });
  ro.observe(app);
  return () => { ro.disconnect(); delete app.dataset.ready; };
}
