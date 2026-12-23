// The shipped forecaster in plain JavaScript: same features, same trees, same numbers as Python.
"use strict";

const HORIZON = 24, WEEK = 168;

function check(payload) {
  if (payload.format !== "tariq-trees-1" || !Array.isArray(payload.models)) throw new Error("not a tree file");
  if (!Array.isArray(payload.usual) || payload.usual.length !== WEEK) throw new Error("bad profile");
  if (!(payload.margin > -1e4 && payload.margin < 1e4)) throw new Error("bad margin");
  const width = payload.features.length;
  for (const model of payload.models)
    for (const t of model.trees) {
      const n = t.value.length;
      for (const k of ["feature", "threshold", "left", "right", "missing_left"])
        if (!Array.isArray(t[k]) || t[k].length !== n) throw new Error("a tree's lists differ in length");
      for (let i = 0; i < n; i++)
        if (t.left[i] !== -1 && !(t.feature[i] >= 0 && t.feature[i] < width && t.left[i] > i && t.left[i] < n && t.right[i] > i && t.right[i] < n))
          throw new Error("a tree points outside itself");
    }
  return payload;
}

// Hours are local clock times without a zone; they are handled as UTC so no daylight
// saving shift is ever applied.
function clock(data, i) {
  const d = new Date(Date.parse(data.start + ":00:00Z") + i * 3600e3);
  const yearStart = Date.UTC(d.getUTCFullYear(), 0, 1);
  const day = Math.floor((Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - yearStart) / 864e5) + 1;
  return { date: d, hour: d.getUTCHours(), weekday: (d.getUTCDay() + 6) % 7, yday: day };
}

function at(values, i) {
  return i >= 0 && i < values.length && values[i] !== null ? values[i] : NaN;
}

function level(data, usual, origin) {
  let seen = 0, expected = 0, n = 0;
  for (let i = Math.max(origin - 23, 0); i <= origin; i++) {
    const v = at(data.volume, i);
    if (Number.isNaN(v)) continue;
    const c = clock(data, i);
    seen += v; expected += usual[c.weekday * 24 + c.hour]; n++;
  }
  return n < 12 ? NaN : seen / expected;
}

// `change` rewrites a target hour's weather or holiday for "what if" views.
function rows(data, usual, origin, change) {
  const v = data.volume, busy = level(data, usual, origin), out = [];
  for (let h = 1; h <= HORIZON; h++) {
    const j = origin + h, c = clock(data, j);
    const hour = {
      holiday: j < v.length && data.holiday[j] >= 0 ? 1 : 0,
      temp_c: at(data.temp_c, j), rain_mm: at(data.rain_mm, j), snow_mm: at(data.snow_mm, j),
      clouds: at(data.clouds, j), weather: j < v.length && data.weather[j] >= 0 ? data.weather[j] : NaN,
    };
    if (change) Object.assign(hour, change(hour));
    out.push([h, c.hour, c.weekday, hour.holiday, c.yday, at(v, origin), at(v, origin - 1),
              at(v, j - 24), at(v, j - WEEK), usual[c.weekday * 24 + c.hour], busy,
              hour.temp_c, hour.rain_mm, hour.snow_mm, hour.clouds, hour.weather]);
  }
  return out;
}

function score(model, x) {
  let s = model.baseline;
  for (const t of model.trees) {
    let i = 0;
    while (t.left[i] !== -1) {
      const value = x[t.feature[i]];
      const left = Number.isNaN(value) ? t.missing_left[i] === 1 : value <= t.threshold[i];
      i = left ? t.left[i] : t.right[i];
    }
    s += t.value[i];
  }
  return s;
}

// Low, middle and high for each of the 24 hours after `origin`.
function day(payload, data, origin, change) {
  return rows(data, payload.usual, origin, change).map((x) => {
    const q = payload.models.map((m) => score(m, x)).sort((a, b) => a - b).map((y) => Math.max(y, 0));
    return [Math.max(q[0] - payload.margin, 0), q[1], q[2] + payload.margin];
  });
}

const Tariq = { check, clock, rows, score, day, HORIZON };
if (typeof module !== "undefined") module.exports = Tariq;
else globalThis.Tariq = Tariq;
