"use strict";
(function () {
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const fmt = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
  const dayName = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  let model, data, day = "2018-04-14", made = -1, what = "recorded", last = null;

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function svg(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.append(e);
    return e;
  }
  const hh = (h) => String(h).padStart(2, "0") + ":00";

  function indexOf(date, hour) {
    return (Date.parse(date + "T00:00:00Z") - Date.parse(data.start + ":00:00Z")) / 3600e3 + hour;
  }

  const CHANGES = {
    recorded: null,
    dry: () => ({ rain_mm: 0, snow_mm: 0, clouds: 0, weather: 0 }),
    snow: () => ({ rain_mm: 0, clouds: 90, weather: data.weather_names.indexOf("Snow") }),
    holiday: () => ({ holiday: 1 }),
  };

  function compute() {
    const origin = indexOf(day, 0) + made;
    const pred = Tariq.day(model, data, origin, CHANGES[what]);
    const hours = pred.map((p, k) => {
      const j = origin + k + 1, c = Tariq.clock(data, j);
      const seen = j < data.volume.length ? data.volume[j] : null;
      return { j, c, low: p[0], mid: p[1], high: p[2], seen, usual: model.usual[c.weekday * 24 + c.hour] };
    });
    return { origin, hours };
  }

  function tiles(f) {
    const peak = f.hours.reduce((a, b) => (b.mid > a.mid ? b : a));
    $("t-peak").textContent = hh(peak.c.hour);
    $("t-peak-note").textContent = fmt.format(peak.mid) + " vehicles expected, " + fmt.format(peak.low) + " to " + fmt.format(peak.high);
    $("t-heavy").textContent = String(f.hours.filter((h) => h.mid >= 5500).length);
    const counted = f.hours.filter((h) => h.seen !== null);
    if (counted.length) {
      const err = counted.reduce((s, h) => s + Math.abs(h.mid - h.seen), 0) / counted.length;
      const inside = counted.filter((h) => h.seen >= h.low && h.seen <= h.high).length;
      $("t-err").textContent = fmt.format(err);
      $("t-err-note").textContent = "vehicles an hour; " + fmt.format(data.results.mean_abs_error["Trees with the hour's weather"]) + " on an average test day";
      $("t-in").textContent = inside + " of " + counted.length;
      $("t-meter").style.width = (100 * inside / counted.length).toFixed(0) + "%";
    } else {
      $("t-err").textContent = "–";
      $("t-err-note").textContent = "no counts recorded for these hours";
      $("t-in").textContent = "–";
      $("t-meter").style.width = "0";
    }
  }

  function totals(f) {
    const sum = (k) => f.hours.reduce((s, h) => s + h[k], 0);
    const counted = f.hours.every((h) => h.seen !== null) ? sum("seen") : null;
    const items = [["Usual", sum("usual")], ["Forecast", sum("mid")], ["Counted", counted]];
    $("totals").replaceChildren(...items.map(([name, v]) => {
      const d = el("div");
      d.append(el("dt", name), el("dd", v === null ? "–" : fmt.format(v)));
      return d;
    }));
  }

  function chart(f) {
    const box = $("chart"), w = box.clientWidth || 800, h = box.clientHeight || 300;
    const m = { l: 48, r: 12, t: 12, b: 28 };
    box.replaceChildren();
    box.setAttribute("viewBox", `0 0 ${w} ${h}`);
    const top = Math.max(7000, ...f.hours.map((x) => Math.max(x.high, x.seen || 0)));
    const X = (k) => m.l + (k + 0.5) * (w - m.l - m.r) / 24;
    const Y = (v) => h - m.b - v / top * (h - m.t - m.b);
    for (let v = 0; v <= top; v += 2000) {
      svg("line", { class: "grid", x1: m.l, x2: w - m.r, y1: Y(v), y2: Y(v) }, box);
      svg("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, box).textContent = fmt.format(v);
    }
    f.hours.forEach((x, k) => {
      if (k % (w < 560 ? 6 : 3) === 0) svg("text", { x: X(k), y: h - 8, "text-anchor": "middle" }, box).textContent = hh(x.c.hour);
    });
    const up = f.hours.map((x, k) => `${X(k)},${Y(x.high)}`), down = f.hours.map((x, k) => `${X(k)},${Y(x.low)}`).reverse();
    svg("polygon", { class: "band", points: up.concat(down).join(" ") }, box);
    svg("polyline", { class: "usual", points: f.hours.map((x, k) => `${X(k)},${Y(x.usual)}`).join(" ") }, box);
    svg("polyline", { class: "mid", points: f.hours.map((x, k) => `${X(k)},${Y(x.mid)}`).join(" ") }, box);
    f.hours.forEach((x, k) => {
      if (x.seen === null) return;
      const out = x.seen < x.low || x.seen > x.high;
      const dot = svg("circle", { class: "seen" + (out ? " out" : ""), cx: X(k), cy: Y(x.seen), r: 4 }, box);
      svg("title", {}, dot).textContent = `${hh(x.c.hour)}: ${fmt.format(x.seen)} counted, ${fmt.format(x.mid)} expected`;
    });
    const first = f.hours[0].c.date;
    $("c-title").textContent = "From " + hh(f.hours[0].c.hour) + " on " + dayName.format(first);
    const names = { recorded: "with the weather as recorded", dry: "if it had been clear and dry", snow: "if it had snowed all day", holiday: "if it had been a holiday" };
    const holiday = f.hours.map((x) => data.holiday[x.j]).find((k) => k >= 0);
    $("c-note").textContent = names[what] + (holiday !== undefined ? " · " + data.holiday_names[holiday] : "");
  }

  function week() {
    const box = $("week"), days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
    const top = Math.max(...model.usual);
    box.replaceChildren();
    days.forEach((d, k) => {
      box.append(el("span", d));
      for (let hour = 0; hour < 24; hour++) {
        const v = model.usual[k * 24 + hour], cell = el("i");
        const a = 0.08 + 0.85 * v / top;
        cell.style.background = `rgba(255,209,102,${a.toFixed(3)})`;
        cell.title = `${d} ${hh(hour)}: ${fmt.format(v)}`;
        box.append(cell);
      }
    });
    const scale = el("div", undefined, "hours");
    ["00", "06", "12", "18", "23"].forEach((t) => scale.append(el("span", t)));
    box.append(scale);
  }

  function drops() {
    $("drop-list").replaceChildren(...data.drops.map((d) => {
      const li = el("li"), b = el("button");
      b.type = "button";
      const when = new Date(Date.parse(d.start + ":00:00Z"));
      b.append(el("span", dayName.format(when) + ", " + hh(when.getUTCHours())),
               el("em", "−" + Math.round(100 * (1 - d.counted / d.expected)) + "%"),
               el("small", `${d.hours} hours, ${fmt.format(d.expected - d.counted)} fewer vehicles than expected · ${d.weather}${d.holiday ? ", " + d.holiday : ""}`));
      b.addEventListener("click", () => { day = d.start.slice(0, 10); made = -1; $("made").value = "-1"; $("day-pick").value = day; show(); $("forecast").scrollIntoView({ behavior: "smooth", block: "start" }); });
      li.append(b);
      return li;
    }));
  }

  function weather() {
    const rows = Object.entries(data.results.by_weather).sort((a, b) => a[1].count_vs_forecast_without_weather - b[1].count_vs_forecast_without_weather);
    const top = Math.max(...rows.map((r) => Math.abs(r[1].count_vs_forecast_without_weather)));
    $("weather").replaceChildren(...rows.map(([name, r]) => {
      const v = r.count_vs_forecast_without_weather, row = el("div", undefined, "bar"), track = el("span", undefined, "track"), b = el("b", undefined, v < 0 ? "down" : "up");
      const share = 50 * Math.abs(v) / top;
      b.style.left = (v < 0 ? 50 - share : 50) + "%";
      b.style.width = share + "%";
      track.append(b);
      track.title = `${fmt.format(r.hours)} forecast hours`;
      row.append(el("span", name), track, el("span", (v > 0 ? "+" : "−") + Math.abs(100 * v).toFixed(1) + "%"));
      return row;
    }));
  }

  function facts() {
    const r = data.results, e = r.mean_abs_error, trees = e["Trees with the hour's weather"], base = e[r.best_baseline];
    const items = [
      [`${fmt.format(trees)} vs ${fmt.format(base)}`, `mean error a day ahead against the usual count for the hour of the week, over ${r.test_days} test days`],
      [`${Math.round(100 * r.range.inside)}%`, "of counted hours fell inside the 80% range"],
      [`${fmt.format(e["Trees without weather"])}`, "error without any weather: on average it adds nothing, because the file holds no snow amounts"],
      [`${fmt.format(r.holidays.trees)} vs ${fmt.format(r.holidays.best_baseline)}`, "error on holidays, against the usual count"],
    ];
    $("facts").replaceChildren(...items.map(([big, text]) => { const li = el("li"); li.append(el("b", big), document.createTextNode(text)); return li; }));
  }

  function horizon() {
    const box = $("horizon"), w = box.clientWidth || 800, h = box.clientHeight || 170, m = { l: 40, r: 12, t: 10, b: 24 };
    const r = data.results.by_horizon, top = 300;
    box.replaceChildren();
    box.setAttribute("viewBox", `0 0 ${w} ${h}`);
    const X = (k) => m.l + k * (w - m.l - m.r) / 23, Y = (v) => h - m.b - v / top * (h - m.t - m.b);
    for (let v = 0; v <= top; v += 100) {
      svg("line", { class: "grid", x1: m.l, x2: w - m.r, y1: Y(v), y2: Y(v) }, box);
      svg("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, box).textContent = String(v);
    }
    [1, 6, 12, 18, 24].forEach((hours) => { svg("text", { x: X(hours - 1), y: h - 6, "text-anchor": "middle" }, box).textContent = hours + " h"; });
    svg("polyline", { class: "usual", points: r.best_baseline.map((v, k) => `${X(k)},${Y(v)}`).join(" ") }, box);
    svg("polyline", { class: "mid", points: r.trees.map((v, k) => `${X(k)},${Y(v)}`).join(" ") }, box);
  }

  function remember() {
    const hash = "#" + day + (made !== -1 ? "/" + made : "") + (what !== "recorded" ? "/" + what : "");
    if (location.hash !== hash) history.replaceState(null, "", hash);
  }
  function fromAddress() {
    const parts = location.hash.slice(1).split("/");
    made = -1;
    what = "recorded";
    if (/^\d{4}-\d{2}-\d{2}$/.test(parts[0]) && parts[0] >= "2017-10-01" && parts[0] <= "2018-09-30") day = parts[0];
    for (const p of parts.slice(1)) {
      if (["-1", "5", "11"].includes(p)) made = Number(p);
      if (p in CHANGES) what = p;
    }
  }

  function show() {
    for (const b of $("what").querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.what === what));
    last = compute();
    tiles(last);
    chart(last);
    totals(last);
    remember();
  }

  async function start() {
    const [m, d] = await Promise.all(["model.json", "data.json"].map((u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u); return r.json(); })));
    model = Tariq.check(m);
    data = d;
    fromAddress();
    $("day-pick").value = day;
    $("made").value = String(made);
    $("day-pick").addEventListener("change", (e) => { if (e.target.value >= "2017-10-01" && e.target.value <= "2018-09-30") { day = e.target.value; show(); } });
    $("made").addEventListener("change", (e) => { made = Number(e.target.value); show(); });
    for (const b of $("what").querySelectorAll("button")) b.addEventListener("click", () => { what = b.dataset.what; show(); });
    window.addEventListener("hashchange", () => { fromAddress(); $("day-pick").value = day; $("made").value = String(made); show(); });
    week(); drops(); weather(); facts(); horizon(); show();
    new ResizeObserver(() => { if (last) chart(last); horizon(); }).observe($("forecast"));
  }

  start().catch((e) => { $("c-title").textContent = "The data could not be loaded (" + e.message + ")."; });
})();
