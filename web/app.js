/* Eco Coach front-end. Vanilla JS, no dependencies, works offline. */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const LANG_NAMES = { en: "English", de: "Deutsch", es: "Español", it: "Italiano", pt: "Português", ru: "Русский", fr: "Français", hi: "हिन्दी" };
const store = {
  get(k, d) { try { const v = localStorage.getItem("eco." + k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("eco." + k, JSON.stringify(v)); } catch { /* private mode */ } },
};
let INFO = null;

/* ------------------------------------------------------------------ api */
async function api(path, opts = {}) {
  const r = await fetch(path, opts);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).error || msg; } catch { /* not json */ }
    throw new Error(msg);
  }
  return r;
}
const postJSON = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

const audioCache = new Map();
async function speak(text, lang, voice, speed = 1) {
  const key = [text, lang, voice, speed].join("|");
  let url = audioCache.get(key);
  if (!url) {
    const blob = await (await postJSON("/api/speak", { text, lang, voice, speed })).blob();
    url = URL.createObjectURL(blob);
    audioCache.set(key, url);
  }
  const a = new Audio(url);
  await a.play();
  return a;
}

/* ----------------------------------------------------------------- tabs */
const TABS = [...document.querySelectorAll("nav button")];
TABS.forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));
document.querySelector("nav").addEventListener("keydown", (e) => {
  const i = TABS.indexOf(document.activeElement); if (i < 0) return;
  const j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: TABS.length - 1 }[e.key];
  if (j === undefined) return;
  e.preventDefault(); const t = TABS[(j + TABS.length) % TABS.length]; showTab(t.dataset.tab); t.focus();
});
function showTab(id) {
  document.querySelectorAll("nav button").forEach((b) => { b.setAttribute("aria-selected", b.dataset.tab === id); b.tabIndex = b.dataset.tab === id ? 0 : -1; });
  document.querySelectorAll(".tab").forEach((s) => s.classList.toggle("active", s.id === id));
  store.set("tab", id);
  if (id === "results") loadResults();
}

/* ---------------------------------------------------------- selectors */
function fillLang(sel, val) {
  sel.innerHTML = INFO.langs.map((l) => `<option value="${esc(l)}">${esc(LANG_NAMES[l] || l)}</option>`).join("");
  sel.value = val;
}
function fillVoice(sel, lang, val) {
  const vs = INFO.voices[lang] || [];
  sel.innerHTML = vs.map((v) => `<option>${esc(v)}</option>`).join("");
  if (vs.includes(val)) sel.value = val;
}
function bindSpeed(input, out) {
  const f = () => (out.textContent = (+input.value).toFixed(2) + "×");
  input.addEventListener("input", f); f();
}

/* ---------------------------------------------------------------- diff */
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function renderDiff(el, diff) {
  el.innerHTML = diff.map((d) => {
    if (d.op === "=") return `<span class="ok">${esc(d.ref)}</span>`;
    if (d.op === "S") return `<span class="sub" title="ouvido: ${esc(d.hyp)}">${esc(d.ref)} <small><span class="sr-only">ouvido como </span>→ ${esc(d.hyp)}</small></span>`;
    if (d.op === "D") return `<span class="del" title="não ouvido"><span class="sr-only">faltou: </span>${esc(d.ref)}</span>`;
    return `<span class="ins" title="a mais"><span class="sr-only">sobrou: </span>+${esc(d.hyp)}</span>`;
  }).join(" ");
}

/* =============================================================== COACH */
const C = {
  lang: $("#c-lang"), voice: $("#c-voice"), level: $("#c-level"), names: $("#c-names"), speed: $("#c-speed"),
  sentence: $("#c-sentence"), rec: $("#c-rec"), meter: $("#c-meter"),
};

function setSentence(text) {
  C.sentence.innerHTML = text.split(/(\s+)/).map((t) => (/^\s+$/.test(t) ? t : `<span class="w" role="button" tabindex="0">${esc(t)}</span>`)).join("");
  C.sentence.dataset.text = text;
  $("#c-result").classList.add("hidden");
}
function currentSentence() { return C.sentence.innerText.trim(); }

async function newSentence() {
  try {
    const r = await (await api(`/api/sentence?lang=${C.lang.value}&level=${C.level.value}&names=${C.names.checked ? 1 : 0}`)).json();
    setSentence(r.text);
  } catch (e) { setSentence("Erro: " + e.message); }
}

C.sentence.addEventListener("click", (e) => {
  const w = e.target.closest(".w");
  if (!w) return;
  const word = w.textContent.replace(/[^\p{L}\p{N}'’-]/gu, "");
  if (!word) return;
  w.classList.add("speaking");
  speak(word, C.lang.value, C.voice.value, 0.8).then((a) => a.addEventListener("ended", () => w.classList.remove("speaking")))
    .catch(() => w.classList.remove("speaking"));
});
C.sentence.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target.classList.contains("w")) { e.preventDefault(); e.target.click(); } });
C.sentence.addEventListener("dblclick", () => { C.sentence.contentEditable = "true"; C.sentence.focus(); });
C.sentence.addEventListener("blur", () => { if (C.sentence.isContentEditable) { C.sentence.contentEditable = "false"; setSentence(currentSentence()); } });

$("#c-listen").addEventListener("click", async (e) => {
  const b = e.currentTarget; b.disabled = true;
  try { const a = await speak(currentSentence(), C.lang.value, C.voice.value, +C.speed.value); a.addEventListener("ended", () => (b.disabled = false)); }
  catch (err) { alert(err.message); b.disabled = false; }
});
$("#c-new").addEventListener("click", newSentence);

/* ---- recording: AudioContext @16 kHz -> Float32 chunks -> WAV ---- */
let rec = null;
async function startRec() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  let ctx;
  try { ctx = new AudioContext({ sampleRate: 16000 }); } catch { ctx = new AudioContext(); }
  const src = ctx.createMediaStreamSource(stream);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  const chunks = [];
  const g = C.meter.getContext("2d");
  const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent");
  const levels = [];
  proc.onaudioprocess = (ev) => {
    const d = ev.inputBuffer.getChannelData(0);
    chunks.push(new Float32Array(d));
    let s = 0; for (let i = 0; i < d.length; i++) s += d[i] * d[i];
    levels.push(Math.min(1, Math.sqrt(s / d.length) * 8)); if (levels.length > 40) levels.shift();
    g.clearRect(0, 0, 160, 36); g.fillStyle = accent;
    levels.forEach((l, i) => { const h = Math.max(2, l * 34); g.fillRect(i * 4, 18 - h / 2, 3, h); });
  };
  src.connect(proc); proc.connect(ctx.destination);
  rec = { stream, ctx, proc, chunks, started: performance.now() };
}
function stopRec() {
  const { stream, ctx, proc, chunks } = rec;
  proc.disconnect(); stream.getTracks().forEach((t) => t.stop());
  const sr = ctx.sampleRate; ctx.close(); rec = null;
  C.meter.getContext("2d").clearRect(0, 0, 160, 36);
  const n = chunks.reduce((a, c) => a + c.length, 0);
  const pcm = new Float32Array(n); let o = 0;
  for (const c of chunks) { pcm.set(c, o); o += c.length; }
  return encodeWav(trimSilence(pcm, sr), sr);
}
function trimSilence(x, sr) {
  const win = Math.floor(sr * 0.02), thr = 0.01;
  let a = 0, b = x.length;
  const loud = (i) => { let s = 0; for (let j = i; j < Math.min(i + win, x.length); j++) s += x[j] * x[j]; return Math.sqrt(s / win) > thr; };
  while (a < b && !loud(a)) a += win;
  while (b > a && !loud(Math.max(0, b - win))) b -= win;
  const pad = Math.floor(sr * 0.15);
  return x.subarray(Math.max(0, a - pad), Math.min(x.length, b + pad));
}
function encodeWav(pcm, sr) {
  const buf = new ArrayBuffer(44 + pcm.length * 2), v = new DataView(buf);
  const w = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  w(0, "RIFF"); v.setUint32(4, 36 + pcm.length * 2, true); w(8, "WAVE"); w(12, "fmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, sr, true);
  v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, "data"); v.setUint32(40, pcm.length * 2, true);
  for (let i = 0; i < pcm.length; i++) v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, pcm[i])) * 0x7fff, true);
  return new Blob([buf], { type: "audio/wav" });
}

C.rec.addEventListener("click", async () => {
  const lbl = $(".lbl", C.rec);
  if (!rec) {
    try { await startRec(); } catch (e) { alert("Microfone indisponível: " + e.message); return; }
    C.rec.classList.add("recording"); lbl.textContent = "Parar e avaliar";
    return;
  }
  C.rec.classList.remove("recording"); lbl.textContent = "Avaliando…"; C.rec.disabled = true;
  const wav = stopRec();
  const ref = currentSentence();
  try {
    const r = await (await api(`/api/hear?lang=${C.lang.value}&ref=${encodeURIComponent(ref)}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: wav })).json();
    showCoachResult(ref, r);
  } catch (e) { alert(e.message); }
  finally { C.rec.disabled = false; lbl.textContent = "Gravar minha voz"; }
});

function showCoachResult(ref, r) {
  const pts = Math.max(0, Math.round(100 * (1 - Math.min(1, r.wer))));
  $("#c-score").textContent = pts;
  $(".score").style.setProperty("--p", pts);
  $("#c-heard").textContent = r.hyp || "(silêncio)";
  renderDiff($("#c-diff"), r.diff);
  const missed = r.diff.filter((d) => d.op === "S" || d.op === "D").map((d) => d.ref);
  $("#c-tip").innerHTML = r.runaway
    ? "O reconhecedor entrou em loop e repetiu a mesma frase várias vezes. Isso acontece com ruído ou outras vozes ao fundo. Tente de novo num lugar mais silencioso."
    : missed.length
    ? `Treine: ${missed.slice(0, 4).map((w) => `<b>${esc(w)}</b>`).join(", ")}. Clique nas palavras da frase para ouvir.` + (r.romanized ? " <i>(Hindi comparado em romanização aproximada.)</i>" : "")
    : "Perfeito, a máquina entendeu tudo. Tente o próximo nível.";
  $("#c-result").classList.remove("hidden");
  const h = store.get("history", []);
  h.unshift({ t: Date.now(), lang: C.lang.value, pts, text: ref });
  store.set("history", h.slice(0, 200));
  renderHistory();
}

function renderHistory() {
  const h = store.get("history", []);
  const today = new Date().toDateString();
  const days = new Set(h.map((x) => new Date(x.t).toDateString()));
  let streak = 0; const d = new Date();
  while (days.has(d.toDateString())) { streak++; d.setDate(d.getDate() - 1); }
  const avg = h.length ? Math.round(h.slice(0, 20).reduce((a, x) => a + x.pts, 0) / Math.min(20, h.length)) : 0;
  $("#c-stats").innerHTML = `
    <div><b>${h.length}</b><small>tentativas</small></div>
    <div><b>${h.filter((x) => new Date(x.t).toDateString() === today).length}</b><small>hoje</small></div>
    <div><b>${avg}</b><small>média (últimas 20)</small></div>
    <div><b>${streak}</b><small>dias seguidos</small></div>`;
  $("#c-history").innerHTML = h.slice(0, 30).map((x) => `<li><b>${esc(x.pts)}</b><span class="lang">${esc(x.lang)}</span><span class="txt">${esc(x.text)}</span></li>`).join("") || `<li class="muted">Grave sua primeira frase.</li>`;
}
$("#c-clear").addEventListener("click", () => { if (confirm("Apagar o histórico deste navegador?")) { store.set("history", []); renderHistory(); } });

/* ============================================================== STUDIO */
const EXAMPLES = {
  en: "Dr. Ehud Ur said the 4-month-old mice are no longer diabetic.",
  pt: "O ingresso custa R$ 25 e o IBGE divulgou alta de 15%.",
  es: "El Dr. García pagó 8,50 € por el billete del 3 de marzo.",
  de: "Dr. Müller zahlte am 3. März 25 € für das Ticket.",
  fr: "Le Dr Dupont a payé 25 € le 3 mars.",
  it: "Il dottor Rossi ha pagato 25 € il 3 marzo.",
  ru: "Доктор Иванов заплатил 25 евро 3 марта.",
  hi: "डॉक्टर शर्मा ने 3 मार्च को 25 रुपये दिए।",
};
const S = { lang: $("#s-lang"), voice: $("#s-voice"), speed: $("#s-speed"), text: $("#s-text"), ctx: $("#s-ctx"), status: $("#s-status") };
$("#s-go").addEventListener("click", async (e) => {
  const b = e.currentTarget; b.disabled = true; S.status.textContent = "sintetizando e transcrevendo…";
  try {
    const body = { text: S.text.value, lang: S.lang.value, voice: S.voice.value, speed: +S.speed.value, context: S.ctx.value.trim() };
    const r = await (await postJSON("/api/roundtrip", body)).json();
    $("#s-audio").src = "data:audio/wav;base64," + r.audio_b64;
    $("#s-heard").textContent = r.hyp;
    renderDiff($("#s-diff"), r.diff);
    $("#s-metrics").innerHTML = [
      `WER ${(r.wer * 100).toFixed(1)}%`, `CER ${(r.cer * 100).toFixed(1)}%`,
      `áudio ${r.audio_sec.toFixed(1)} s`, `TTS ${(r.tts_sec * 1000).toFixed(0)} ms`, `ASR ${(r.asr_sec * 1000).toFixed(0)} ms`,
      `TTS ${(r.audio_sec / r.tts_sec).toFixed(0)}× tempo real`, r.romanized ? "Hindi: romanização aproximada" : "", r.runaway ? "⚠ ASR em loop" : "",
      r.context_dropped && r.context_dropped.length ? `contexto: só os 5 primeiros nomes (ignorados: ${esc(r.context_dropped.join(", "))})` : "",
    ].filter(Boolean).map((m) => `<span>${m}</span>`).join("");
    $("#s-result").classList.remove("hidden");
    S.status.textContent = "";
  } catch (err) { S.status.textContent = "Erro: " + err.message; }
  b.disabled = false;
});
$("#s-best").addEventListener("click", async (e) => {
  const b = e.currentTarget; b.disabled = true; S.status.textContent = `testando ${INFO.voices[S.lang.value].length} vozes…`;
  try {
    const r = await (await postJSON("/api/bestvoice", { text: S.text.value, lang: S.lang.value })).json();
    $("#s-rank-body").innerHTML = `<div class="rank">${r.ranking.map((x) => `
      <span>${esc(x.voice)} <button class="ghost" data-v="${esc(x.voice)}">▶</button></span>
      <div class="bar" title="clareza"><i style="width:${Math.max(2, 100 * (1 - Math.min(1, x.wer)))}%"></i></div>
      <span class="muted">${(x.wer * 100).toFixed(0)}% WER</span>
      <div class="hyp">${esc(x.hyp)}</div>`).join("")}</div>`;
    $("#s-rank").classList.remove("hidden");
    S.status.textContent = "";
  } catch (err) { S.status.textContent = "Erro: " + err.message; }
  b.disabled = false;
});
$("#s-lint").addEventListener("click", async (e) => {
  const b = e.currentTarget; b.disabled = true; S.status.textContent = "testando reescritas com 3 vozes…";
  try {
    const r = await (await postJSON("/api/lint", { text: S.text.value, lang: S.lang.value })).json();
    const names = Object.keys(r.scores).sort((a, b) => r.scores[a] - r.scores[b]);
    $("#s-lint-body").innerHTML = `<p class="muted">${r.improves
      ? `A máquina entende melhor a versão <b>${esc(r.best)}</b>.`
      : "Nenhuma reescrita automática ajudou; o texto original já é o melhor que dá."}
      ${r.risky.length ? `Palavras de risco: ${r.risky.map((w) => `<b>${esc(w)}</b>`).join(", ")}.` : ""}</p>
      <div class="rank">${names.map((n) => `
        <span>${esc(n)}</span>
        <div class="bar"><i style="width:${Math.max(2, 100 * (1 - Math.min(1, r.scores[n])))}%"></i></div>
        <span class="muted">${(r.scores[n] * 100).toFixed(0)}% WER</span>
        <div class="hyp">${esc(r.rewrites[n])} ${n !== "original" ? `<button class="ghost" data-use="${esc(n)}">usar</button>` : ""}</div>`).join("")}</div>`;
    $("#s-lint-body").querySelectorAll("[data-use]").forEach((x) => x.addEventListener("click", () => { S.text.value = r.rewrites[x.dataset.use]; }));
    $("#s-lintbox").classList.remove("hidden");
    S.status.textContent = "";
  } catch (err) { S.status.textContent = "Erro: " + err.message; }
  b.disabled = false;
});
$("#s-rank-body").addEventListener("click", (e) => {
  const v = e.target.dataset?.v; if (v) speak(S.text.value, S.lang.value, v, +S.speed.value);
});

/* ============================================================= RESULTS */
let resultsLoaded = false;
const pct = (x, d = 1) => (x * 100).toFixed(d) + "%";

function barChart(rows, { label, value, lo, hi, fmt = pct, width = 900, rowH = 26, max }) {
  const left = 130, right = 70, h = rows.length * rowH + 24;
  const m = max ?? Math.max(...rows.map((r) => (hi ? r[hi] : r[value]))) * 1.05;
  const x = (v) => left + (v / m) * (width - left - right);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => t * m);
  const desc = rows.map((r) => `${r[label]}: ${fmt(r[value])}`).join("; ");
  return `<svg class="chart" viewBox="0 0 ${width} ${h}" role="img" aria-label="${esc(desc)}">
    ${ticks.map((t) => `<line class="grid" x1="${x(t)}" x2="${x(t)}" y1="0" y2="${h - 20}"/><text x="${x(t)}" y="${h - 4}" text-anchor="middle">${fmt(t, 0)}</text>`).join("")}
    ${rows.map((r, i) => {
      const y = i * rowH + 4;
      return `<text class="lbl" x="${left - 10}" y="${y + rowH / 2 + 1}" text-anchor="end" dominant-baseline="middle">${esc(r[label])}</text>
        <rect class="barv" x="${left}" y="${y + 4}" width="${Math.max(1, x(r[value]) - left)}" height="${rowH - 10}" rx="3"/>
        ${lo ? `<line class="ci" x1="${x(r[lo])}" x2="${x(r[hi])}" y1="${y + rowH / 2}" y2="${y + rowH / 2}"/>` : ""}
        <text x="${x(hi ? r[hi] : r[value]) + 6}" y="${y + rowH / 2 + 1}" dominant-baseline="middle">${fmt(r[value])}</text>`;
    }).join("")}
  </svg>`;
}

const PALETTE = ["#c47a12", "#2f5fb3", "#2f7d4f", "#b3261e", "#7a4fb3", "#1f8a8a", "#8a6d1f", "#b34f8a"];
function lineChart(series, xs, { width = 900, height = 300, xfmt = (v) => v, yfmt = pct, ymax } = {}) {
  const L = 50, R = 20, T = 10, B = 30;
  const all = series.flatMap((s) => s.ys.filter((v) => v != null));
  const m = ymax ?? Math.max(...all) * 1.08;
  const x = (i) => L + (i / (xs.length - 1)) * (width - L - R);
  const y = (v) => T + (1 - Math.min(v, m) / m) * (height - T - B);  // values above ymax are clipped
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => t * m);
  const desc = series.map((s) => `${s.name}: ${s.ys.map((v, i) => `${xfmt(xs[i])} ${v == null ? "–" : yfmt(v)}`).join(", ")}`).join("; ");
  return `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(desc)}">
    ${ticks.map((t) => `<line class="grid" x1="${L}" x2="${width - R}" y1="${y(t)}" y2="${y(t)}"/><text x="${L - 8}" y="${y(t)}" text-anchor="end" dominant-baseline="middle">${yfmt(t, 0)}</text>`).join("")}
    ${xs.map((v, i) => `<text x="${x(i)}" y="${height - 8}" text-anchor="middle">${esc(xfmt(v))}</text>`).join("")}
    ${series.map((s, k) => {
      const pts = s.ys.map((v, i) => (v == null ? null : [x(i), y(v)])).filter(Boolean);
      const c = PALETTE[k % PALETTE.length];
      return `<polyline fill="none" stroke="${c}" stroke-width="2.2" points="${pts.map((p) => p.join(",")).join(" ")}"/>` +
        pts.map((p) => `<circle cx="${p[0]}" cy="${p[1]}" r="3.2" fill="${c}"><title>${esc(s.name)}</title></circle>`).join("");
    }).join("")}
  </svg>
  <div class="legend-inline">${series.map((s, k) => `<span><i style="background:${PALETTE[k % PALETTE.length]}"></i>${esc(s.name)}</span>`).join("")}</div>`;
}

async function loadResults() {
  if (resultsLoaded) return;
  const body = $("#r-body");
  let R;
  try { R = await (await api("/api/results")).json(); }
  catch (e) { body.innerHTML = `<p class="muted">${esc(e.message)}</p>`; return; }
  resultsLoaded = true;
  const k = R.kpis;
  let html = `<div class="kpis">
    <div class="kpi"><b>${k.sentences.toLocaleString("pt-BR")}</b><small>idas e voltas avaliadas</small></div>
    <div class="kpi"><b>${k.audio_hours.toFixed(1)} h</b><small>de fala sintetizada</small></div>
    <div class="kpi"><b>${pct(k.wer_7langs)}</b><small>WER médio (7 idiomas, áudio limpo)</small></div>
    <div class="kpi"><b>${k.tts_x_realtime.toFixed(0)}×</b><small>TTS mais rápido que tempo real (CPU)</small></div>
  </div>`;
  if (R.by_lang) html += `<article class="card"><h3>Inteligibilidade por idioma</h3>
    ${barChart(R.by_lang.filter((r) => r.lang !== "hi").map((r) => ({ ...r, name: LANG_NAMES[r.lang] })), { label: "name", value: "wer", lo: "wer_lo", hi: "wer_hi" })}
    <p class="chart-note">WER de ida e volta (TTS → ASR) nas mesmas frases paralelas do FLORES‑101, todas as vozes. Linha = IC 95% por bootstrap.
    ${R.hindi ? `Hindi (fora do gráfico): WER de script nativo ${pct(R.hindi.wer)}, CER romanizada ≈ ${pct(R.hindi.cer_rom)}; o ASR escreve Hindi em alfabeto latino.` : ""}</p></article>`;
  if (R.by_voice) html += `<article class="card"><h3>Ranking de vozes</h3>
    ${barChart(R.by_voice.filter((r) => r.lang !== "hi").map((r) => ({ ...r, name: `${r.voice} (${r.lang})` })), { label: "name", value: "wer", rowH: 20 })}
    <p class="chart-note">Mesmas frases para todas as vozes de um idioma; compare dentro do idioma.</p></article>`;
  if (R.noise) html += `<article class="card"><h3>Robustez a ruído</h3>${lineChart(R.noise.series, R.noise.conditions, { xfmt: (c) => c, ymax: 1 })}
    <p class="chart-note">Primeira voz de cada idioma; ruído branco, três vozes concorrentes (babble) e canal telefônico de 8 kHz. Eixo cortado em 100%: com vozes concorrentes a 0 dB o WER passa de 200%, porque o ASR transcreve as outras vozes e às vezes entra em loop.</p></article>`;
  if (R.speed) html += `<article class="card"><h3>Velocidade da fala × inteligibilidade</h3>${lineChart(R.speed.series, R.speed.speeds, { xfmt: (s) => s + "×" })}</article>`;
  if (R.sizes) html += `<article class="card"><h3>Tamanho do modelo × inteligibilidade</h3>${lineChart(R.sizes.series, R.sizes.models)}
    <p class="chart-note">Mesmas frases nos três tamanhos do Kitten‑TTS 2. Quanto menor a linha, mais o ASR entende.</p></article>`;
  if (R.tables) for (const t of R.tables) html += `<article class="card"><h3>${esc(t.title)}</h3><table class="t"><tr>${t.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
    ${t.rows.map((r) => `<tr>${r.map((v) => `<td class="${typeof v === "number" ? "n" : ""}">${typeof v === "number" ? (t.pct ? pct(v) : v) : esc(v)}</td>`).join("")}</tr>`).join("")}</table>
    ${t.note ? `<p class="chart-note">${esc(t.note)}</p>` : ""}</article>`;
  body.innerHTML = html;
  body.removeAttribute("aria-busy");
}

/* ---------------------------------------------------------------- init */
(async function init() {
  try { INFO = await (await api("/api/info")).json(); }
  catch (e) { document.querySelector("main").innerHTML = `<p class="card">Servidor indisponível: ${esc(e.message)}</p>`; return; }
  $("#device").textContent = "ASR em " + INFO.device.toUpperCase();
  const prefs = store.get("prefs", { lang: "pt", voice: null, slang: "en" });
  fillLang(C.lang, prefs.lang); fillVoice(C.voice, C.lang.value, prefs.voice);
  fillLang(S.lang, prefs.slang); fillVoice(S.voice, S.lang.value);
  const save = () => store.set("prefs", { lang: C.lang.value, voice: C.voice.value, slang: S.lang.value });
  C.lang.addEventListener("change", () => { fillVoice(C.voice, C.lang.value); save(); newSentence(); });
  C.voice.addEventListener("change", save);
  C.level.addEventListener("change", newSentence);
  C.names.addEventListener("change", newSentence);
  const isExample = () => Object.values(EXAMPLES).includes(S.text.value.trim());
  S.lang.addEventListener("change", () => {
    fillVoice(S.voice, S.lang.value); save();
    if (isExample()) S.text.value = EXAMPLES[S.lang.value] || S.text.value;
  });
  if (isExample()) S.text.value = EXAMPLES[S.lang.value] || S.text.value;
  bindSpeed(C.speed, $("#c-speed-o")); bindSpeed(S.speed, $("#s-speed-o"));
  renderHistory();
  newSentence();
  showTab(store.get("tab", "coach"));
})();
