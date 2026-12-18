// Apna Anaj - frontend (Tier 1). Talks to the Python API at /api/*
const state = { lang: "en", crop: null, horizon: 30, crops: [], charts: {} };

try { state.lang = localStorage.getItem("lang") === "hi" ? "hi" : "en"; } catch (e) { /* storage blocked */ }

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function t(key, vars = {}) {
  let s = (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
  for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, v);
  return s;
}

const inr = (n) => "₹" + new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(n);
const pct = (n, sign = true) => (sign && n > 0 ? "+" : "") + n.toFixed(1) + "%";
const locale = () => (state.lang === "hi" ? "hi-IN" : "en-IN");
const fmtDate = (iso) =>
  new Date(iso + "T00:00:00").toLocaleDateString(locale(), { day: "numeric", month: "short" });
const cropName = (c) => (state.lang === "hi" ? c.name_hi : c.name_en);

async function api(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json();
}

function showError(show) {
  const el = $("error");
  el.hidden = !show;
  if (show) el.textContent = t("error");
}

function applyStaticText() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  $("lang-en").classList.toggle("active", state.lang === "en");
  $("lang-hi").classList.toggle("active", state.lang === "hi");
}

// ------------------------------------------------------------- rendering ---
function renderCrops() {
  $("crops").innerHTML = state.crops
    .map((c) => {
      const up = c.change_30d_pct >= 0;
      return `<button type="button" class="crop ${c.slug === state.crop ? "active" : ""}" data-slug="${esc(c.slug)}">
        <span class="crop-name">${esc(cropName(c))}</span>
        <span class="crop-price">${inr(c.current_price)}</span>
        <span class="crop-change ${up ? "up" : "down"}">${up ? "▲" : "▼"} ${pct(Math.abs(c.change_30d_pct), false)}</span>
      </button>`;
    })
    .join("");
  document.querySelectorAll(".crop").forEach((b) =>
    b.addEventListener("click", () => { state.crop = b.dataset.slug; renderCrops(); loadCrop(); })
  );
}

function renderAdvice(f) {
  const a = f.advice;
  const crop = state.crops.find((c) => c.slug === state.crop);
  const unit = t("per_quintal");
  let icon, cls, title, text;
  if (a.action === "hold") {
    icon = "⏳"; cls = "hold";
    title = t("hold_title", { n: a.days_to_wait });
    text = t("hold_text", { price: inr(a.best_price), unit, date: fmtDate(a.best_date), pct: pct(a.expected_gain_pct, false) });
  } else if (a.action === "sell_now") {
    icon = "✅"; cls = "sell"; title = t("sell_title"); text = t("sell_text");
  } else {
    icon = "➖"; cls = "neutral"; title = t("neutral_title"); text = t("neutral_text");
  }
  const mape = f.backtest_mape_pct;
  $("advice").className = `card advice ${cls}`;
  $("advice").innerHTML = `
    <p class="eyebrow">${esc(t("advice_title"))} · ${esc(crop ? cropName(crop) : "")}</p>
    <div class="advice-icon">${icon}</div>
    <h2>${esc(title)}</h2>
    <p class="advice-text">${esc(text)}</p>
    <div class="meter">
      <span>${esc(t("confidence"))}</span>
      <strong class="conf ${esc(f.confidence)}">${esc(t("conf_" + f.confidence))}</strong>
    </div>
    ${mape != null ? `<p class="hint">${esc(t("accuracy", { pct: mape.toFixed(1) }))}</p>` : ""}`;
}

function renderStats(stats) {
  const up = stats.change_30d_pct >= 0;
  const items = [
    [t("current"), inr(stats.current_price), t("per_quintal"), ""],
    [t("change30"), (up ? "▲ " : "▼ ") + pct(Math.abs(stats.change_30d_pct), false), "", up ? "up" : "down"],
    [t("high52"), inr(stats.high_52w), t("per_quintal"), ""],
    [t("low52"), inr(stats.low_52w), t("per_quintal"), ""],
  ];
  $("stats").innerHTML = items
    .map(([label, value, sub, cls]) => `<div class="stat card"><span>${esc(label)}</span><strong class="${cls}">${esc(value)}</strong><small>${esc(sub)}</small></div>`)
    .join("");
}

function renderPriceChart(hist, f) {
  const nh = hist.dates.length;
  const nulls = (n) => Array(n).fill(null);
  const last = hist.prices[nh - 1];
  const labels = hist.dates.concat(f.dates);
  const bridge = (arr) => nulls(nh - 1).concat([last], arr);

  if (state.charts.price) state.charts.price.destroy();
  state.charts.price = new Chart($("priceChart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "upper", data: bridge(f.upper), borderColor: "transparent", backgroundColor: "transparent", pointRadius: 0, fill: false },
        { label: t("range"), data: bridge(f.lower), borderColor: "transparent", backgroundColor: "rgba(232,163,23,0.22)", pointRadius: 0, fill: "-1" },
        { label: t("past"), data: hist.prices.concat(nulls(f.dates.length)), borderColor: "#2f6b3a", backgroundColor: "#2f6b3a", borderWidth: 2.5, pointRadius: 0, tension: 0.25 },
        { label: t("forecast"), data: bridge(f.predicted), borderColor: "#d98b00", backgroundColor: "#d98b00", borderWidth: 2.5, borderDash: [7, 5], pointRadius: 0, tension: 0.25 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { labels: { filter: (item) => item.datasetIndex !== 0, usePointStyle: true } },
        tooltip: {
          filter: (item) => item.datasetIndex !== 0 && item.parsed.y !== null,
          callbacks: {
            title: (items) => fmtDate(items[0].label),
            label: (ctx) => `${ctx.dataset.label}: ${inr(ctx.parsed.y)}`,
          },
        },
      },
      scales: {
        x: { grid: { display: false }, ticks: { maxTicksLimit: 8, maxRotation: 0, callback(v) { return fmtDate(this.getLabelForValue(v)); } } },
        y: { ticks: { callback: (v) => inr(v) } },
      },
    },
  });
}

function renderSeasonChart(months) {
  const best = Math.max(...months.map((m) => m.index));
  if (state.charts.season) state.charts.season.destroy();
  state.charts.season = new Chart($("seasonChart"), {
    type: "bar",
    data: {
      labels: months.map((m) => MONTHS[state.lang][m.month - 1]),
      datasets: [{
        label: t("index"),
        data: months.map((m) => m.index),
        backgroundColor: months.map((m) => (m.index === best ? "#2f6b3a" : m.index >= 100 ? "#8fbf8f" : "#e6c98a")),
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { suggestedMin: 80, ticks: { callback: (v) => v } }, x: { grid: { display: false } } },
    },
  });
}

// --------------------------------------------------------------- loading ---
async function loadCrop() {
  if (!state.crop) return;
  try {
    showError(false);
    const [hist, f, season] = await Promise.all([
      api(`/api/prices/${state.crop}?days=180`),
      api(`/api/forecast/${state.crop}?horizon=${state.horizon}`),
      api(`/api/seasonality/${state.crop}`),
    ]);
    const crop = state.crops.find((c) => c.slug === state.crop);
    $("chart-title").textContent = t("price_trend", { crop: crop ? cropName(crop) : "" }) + ` (${t("per_quintal")})`;
    renderAdvice(f);
    renderStats(hist.stats);
    renderPriceChart(hist, f);
    renderSeasonChart(season.months);
  } catch (err) {
    console.error(err);
    showError(true);
  }
}

async function init() {
  applyStaticText();
  $("horizon").value = String(state.horizon);
  $("lang-en").addEventListener("click", () => setLang("en"));
  $("lang-hi").addEventListener("click", () => setLang("hi"));
  $("horizon").addEventListener("change", (e) => { state.horizon = Number(e.target.value); loadCrop(); });
  try {
    if (typeof Chart === "undefined") throw new Error("Chart.js failed to load");
    state.crops = await api("/api/crops");
    state.crop = (state.crops.find((c) => c.slug === "wheat") || state.crops[0]).slug;
    renderCrops();
    await loadCrop();
  } catch (err) {
    console.error(err);
    showError(true);
  }
}

function setLang(lang) {
  state.lang = lang;
  try { localStorage.setItem("lang", lang); } catch (e) { /* ignore */ }
  applyStaticText();
  if (state.crops.length) { renderCrops(); loadCrop(); }
}

init();
