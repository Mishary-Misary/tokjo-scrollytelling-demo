"use strict";
(function () {
  const $ = (s) => document.querySelector(s);
  const NS = "http://www.w3.org/2000/svg";
  const EXTENT = { west: 136.9, east: 141.7, north: 38.3915, south: 34.5085 };
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const steps = [...document.querySelectorAll(".step")];
  let MAP = null, current = -1, view = null, raf = 0, parts = null;

  const el = (tag, attrs, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  /* 正規化座標（物語の地図を0〜1）→ SVG座標（2500〜5000） */
  const xy = (p) => [2500 + p[0] * 2500, 2500 + p[1] * 2500];
  const polyD = (pts, close) => "M" + pts.map((p) => xy(p).map((v) => v.toFixed(1)).join(" ")).join("L") + (close ? "Z" : "");
  const lonLat = (lon, lat) => [
    2500 + ((lon - EXTENT.west) / (EXTENT.east - EXTENT.west)) * 2500,
    2500 + ((EXTENT.north - lat) / (EXTENT.north - EXTENT.south)) * 2500,
  ];

  /* ---------- テーマ ---------- */
  const themeBtn = $("#theme");
  const themes = ["auto", "light", "dark"], themeNames = { auto: "自動", light: "ライト", dark: "ダーク" };
  let theme = document.documentElement.dataset.theme || "auto";
  const showTheme = () => { themeBtn.textContent = "テーマ：" + themeNames[theme]; };
  themeBtn.hidden = false;
  showTheme();
  themeBtn.addEventListener("click", () => {
    theme = themes[(themes.indexOf(theme) + 1) % themes.length];
    if (theme === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("theme", theme); } catch (e) { /* 保存できなくても動く */ }
    showTheme();
  });

  /* ---------- 地図 ---------- */
  function baseLayers(svg) {
    el("rect", { class: "m-sea", x: 0, y: 0, width: 7500, height: 7500 }, svg);
    el("path", { class: "m-land", d: MAP.land }, svg);
    el("path", { class: "m-coast", d: MAP.coast }, svg);
    el("path", { class: "m-border", d: MAP.border }, svg);
  }

  function buildMap() {
    const svg = $("#map");
    svg.textContent = "";
    baseLayers(svg);
    el("path", { class: "m-rail", d: MAP.rail }, svg);
    parts = {
      melt: el("path", { class: "m-melt", d: "" }, svg),
      ring: el("path", { class: "m-ring", d: polyD(MAP.zones.circle, true) }, svg),
      outer: el("path", { class: "m-outer", d: polyD(MAP.zones.outer) }, svg),
      dots: MAP.dots.map((layer) => {
        const g = el("g", {}, svg);
        for (const [kind, d] of layer.paths) el("path", { class: `m-dot m-${kind} m-${layer.id}`, d }, g);
        return { id: layer.id, from: layer.from, g };
      }),
      labels: el("g", { "aria-hidden": "true" }, svg),
    };
  }

  /* 章の範囲を、表示領域の縦横比に合わせた viewBox にする */
  function target(i) {
    const [w0, s, e, n] = MAP.chapters[i].bounds;
    const [x1, y1] = lonLat(w0, n), [x2, y2] = lonLat(e, s);
    const box = $("#mapbox"), ratio = box.clientWidth / Math.max(1, box.clientHeight);
    let w = (x2 - x1) * 1.12, h = (y2 - y1) * 1.12;
    if (w / h < ratio) w = h * ratio; else h = w / ratio;
    return { cx: (x1 + x2) / 2, cy: (y1 + y2) / 2, w, h };
  }

  function applyView(v) {
    view = v;
    $("#map").setAttribute("viewBox", `${v.cx - v.w / 2} ${v.cy - v.h / 2} ${v.w} ${v.h}`);
  }

  function moveTo(to) {
    cancelAnimationFrame(raf);
    if (!view || reduce.matches) { applyView(to); drawLabels(); return; }
    const from = view, start = performance.now(), dur = 300;
    parts.labels.textContent = "";
    const tick = (now) => {
      const t = Math.min(1, (now - start) / dur), k = 1 - Math.pow(1 - t, 3);
      const w = from.w * Math.pow(to.w / from.w, k);
      applyView({ cx: from.cx + (to.cx - from.cx) * k, cy: from.cy + (to.cy - from.cy) * k, w, h: w * (to.h / to.w) });
      if (t < 1) raf = requestAnimationFrame(tick);
      else { applyView(to); drawLabels(); }
    };
    raf = requestAnimationFrame(tick);
  }

  /* ラベルは画面上で12px。重なるものは省く（地点名は本文にも載せる） */
  function drawLabels() {
    const g = parts.labels, c = MAP.chapters[current], m = MAP.markers;
    g.textContent = "";
    const unit = view.w / Math.max(1, $("#mapbox").clientWidth);
    const list = c.events.map((e) => ({ name: e.name, p: e.p, side: e.side, point: true }));
    if (c.flags.nodes) m.nodes.forEach((s) => list.push({ ...s, point: true }));
    (c.flags.sites || []).forEach((key) => (m[key] || []).forEach((s) => list.push({ ...s, point: true })));
    if (c.flags.rim) m.rim.forEach((s) => list.push({ ...s, point: true }));
    if (c.flags.major) m.major.forEach((s) => list.push({ ...s, point: true }));
    m.prefs.forEach((s) => list.push({ ...s, pref: true }));
    m.cities.forEach((s) => list.push({ ...s }));
    const placed = [];
    const vx = view.cx - view.w / 2, vy = view.cy - view.h / 2;
    const inside = (x, y) => x >= vx && x <= vx + view.w && y >= vy && y <= vy + view.h;
    /* 先に地点の丸を置き、ラベルがその上に重ならないようにする */
    for (const item of list.filter((s) => s.point)) {
      const [x, y] = xy(item.p);
      if (!inside(x, y)) continue;
      el("circle", { class: "m-point", cx: x, cy: y, r: 4 * unit, "stroke-width": 2 }, g);
      placed.push([x - 4 * unit, y - 4 * unit, 8 * unit, 8 * unit]);
    }
    const gap = 2 * unit;
    for (const item of list) {
      const [x, y] = xy(item.p);
      if (!inside(x, y)) continue;
      const w = [...item.name].length * 12 * unit, h = 16 * unit;
      const sides = item.point ? (item.side === "left" ? ["left", "right"] : ["right", "left"]) : ["center"];
      for (const side of sides) {
        const bx = side === "left" ? x - 8 * unit - w : side === "right" ? x + 8 * unit : x - w / 2;
        const by = y - h / 2;
        if (bx < vx || bx + w > vx + view.w) continue;
        if (placed.some((r) => bx - gap < r[0] + r[2] && bx + w + gap > r[0] && by - gap < r[1] + r[3] && by + h + gap > r[1])) continue;
        placed.push([bx, by, w, h]);
        const t = el("text", { class: item.pref ? "m-label m-pref" : "m-label", x: bx, y: y + 4 * unit, "font-size": 12 * unit, "stroke-width": 4 * unit }, g);
        t.textContent = item.name;
        break;
      }
    }
  }

  const visible = (layer, i) => {
    const c = MAP.chapters[i];
    if (layer.id === "x4") return i === 1;
    if (layer.id === "x5") return c.flags.live;
    return c.time >= layer.from;
  };

  function show(i) {
    const c = MAP.chapters[i];
    $("#hud-area").textContent = c.area;
    $("#hud-count").textContent = c.countText + "件";
    $("#hud-status").textContent = c.status;
    parts.melt.setAttribute("d", polyD(MAP.melt[i], true));
    parts.ring.style.display = c.flags.zones ? "" : "none";
    parts.outer.style.display = c.flags.zones === "full" ? "" : "none";
    parts.dots.forEach((d) => { d.g.style.display = visible(d, i) ? "" : "none"; });
    $("#map").setAttribute("aria-label", `関東の災害拡散地図。${c.clock}、${c.title}。累計${c.countText}件（模式）。`);
    moveTo(target(i));
  }

  /* ---------- 章の切り替え ---------- */
  function activeIndex() {
    const stage = $(".stage").getBoundingClientRect();
    const beside = matchMedia("(min-width: 840px)").matches;
    const line = beside ? innerHeight * 0.45 : Math.min(innerHeight - 96, Math.max(0, stage.bottom) + 96);
    let found = 0;
    steps.forEach((s, n) => { if (s.getBoundingClientRect().top <= line) found = n; });
    return found + 1; /* data-i は1始まり */
  }

  function update(force) {
    const i = activeIndex();
    if (i === current && !force) return;
    current = i;
    steps.forEach((s) => {
      if (+s.dataset.i === i) s.setAttribute("aria-current", "step");
      else s.removeAttribute("aria-current");
    });
    $("#pos").textContent = `${i} / ${steps.length}`;
    $("#prev").setAttribute("aria-disabled", String(i <= 1));
    $("#next").setAttribute("aria-disabled", String(i >= steps.length));
    if (MAP) show(i);
  }

  function go(delta) {
    const i = Math.min(steps.length, Math.max(1, current + delta));
    if (i === current) {
      $("#live").textContent = delta < 0 ? "最初の章です" : "最後の章です";
      return;
    }
    const step = $("#ch-" + i);
    step.scrollIntoView({ behavior: "auto", block: "start" });
    update();
    const c = step.querySelector("h3").textContent;
    $("#live").textContent = `章 ${i} / ${steps.length}：${c}`;
  }
  $("#prev").addEventListener("click", () => go(-1));
  $("#next").addEventListener("click", () => go(1));

  let queued = false;
  addEventListener("scroll", () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; update(); markNav(); });
  }, { passive: true });

  /* ナビの現在地 */
  const navLinks = [...document.querySelectorAll(".nav a")];
  function markNav() {
    let active = null;
    navLinks.forEach((a) => {
      const r = $(a.getAttribute("href")).getBoundingClientRect();
      if (r.top <= innerHeight / 2 && r.bottom > innerHeight / 2) active = a;
    });
    navLinks.forEach((a) => (a === active ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")));
  }

  /* ---------- 演出の見本（地図を使うもの） ---------- */
  function miniMap(i, label, size, withDots) {
    const svg = el("svg", { viewBox: `${3940 - size / 2} ${4230 - size / 2} ${size} ${size}`, role: "img", "aria-label": label });
    baseLayers(svg);
    el("path", { class: "m-melt", d: polyD(MAP.melt[i], true) }, svg);
    el("path", { class: "m-ring", d: polyD(MAP.zones.circle, true) }, svg);
    if (withDots) {
      MAP.dots.filter((l) => visible(l, i) && l.id !== "x3").forEach((l) => l.paths.forEach(([kind, d]) => el("path", { class: `m-dot m-${kind}`, d }, svg)));
    }
    return svg;
  }

  function buildSamples() {
    const frames = $("#frames");
    frames.textContent = "";
    [[3, "2017年12月17日 08:40"], [9, "12月17日 21:00"], [18, "2018年春（最大）"], [24, "2043年12月"]].forEach(([i, label]) => {
      const li = document.createElement("li");
      li.appendChild(miniMap(i, `融解域の地図、${label}`, 900, false));
      const s = document.createElement("span");
      s.textContent = label;
      li.appendChild(s);
      frames.appendChild(li);
    });
    $("#before").replaceChildren(miniMap(3, "2017年12月17日08:40の分布", 900, true));
    $("#after").replaceChildren(miniMap(18, "2018年春の分布", 900, true));
    const range = $("#compare-range input");
    const wipe = (v) => { $("#compare").style.setProperty("--wipe", v); range.value = v; range.setAttribute("aria-valuetext", `事後を${v}%表示`); };
    range.oninput = () => wipe(range.value);
    document.querySelectorAll("[data-wipe]").forEach((b) => { b.onclick = () => wipe(b.dataset.wipe); });
    wipe(50);
    $("#compare-controls").hidden = false;
    $("#compare-range").hidden = false;
  }

  /* 黒塗り：既定は開示。ボタンは開示状態を固定する */
  const unredact = $("#unredact");
  unredact.hidden = false;
  unredact.setAttribute("aria-pressed", "false");
  unredact.addEventListener("click", () => {
    unredact.setAttribute("aria-pressed", String(unredact.getAttribute("aria-pressed") !== "true"));
  });

  /* ---------- 読み込み ---------- */
  function load() {
    $("#map-error").hidden = true;
    $("#map-loading").hidden = false;
    const s = document.createElement("script");
    s.src = "data/map.js";
    s.onload = () => {
      MAP = window.MAP;
      $("#map-loading").hidden = true;
      $("#map").removeAttribute("hidden");
      buildMap();
      buildSamples();
      view = null;
      current = -1;
      update(true);
    };
    s.onerror = () => {
      s.remove();
      $("#map-loading").hidden = true;
      $("#map-error").hidden = false;
    };
    document.body.appendChild(s);
  }
  $("#map-retry").addEventListener("click", load);

  new ResizeObserver(() => { if (MAP && current > 0) { cancelAnimationFrame(raf); applyView(target(current)); drawLabels(); } }).observe($("#mapbox"));
  update(true);
  markNav();
  load();
})();
