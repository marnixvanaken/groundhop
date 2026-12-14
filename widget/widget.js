// GroundHop: mijn komende wedstrijden, uit de selectie van de app op GitHub.
const SRC = "https://raw.githubusercontent.com/marnixvanaken/groundhop/main/data/";
const TM = id => "https://www.transfermarkt.nl/spielbericht/index/spielbericht/" + id;
const LOC = "nl-NL";

// from parts.js, as it is
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const system = ({ ground = { light: "#FFFFFF", dark: "#1F1F1F" }, well = { light: "#F4F4F4", dark: "#2C2C2C" }, ink = { light: "#1A1A1A", dark: "#EFEFEF" }, gray = { light: "#1A1A1AB3", dark: "#EFEFEFB3" }, accent = ink, muted = { light: "#1A1A1A9E", dark: "#EFEFEF8C" } } = {}) => {
  const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: ink, lineLimit: 1, ...o }), pill = (label, color, { icon, font = 15, ...o }) => HStack({ spacing: 6, clip: "capsule", ...o }, icon ? Icon(icon, { font: 17, weight: "semibold", color }) : null, t(label, font, "semibold", { color, padding: { trailing: icon ? 4 : 0 } }));
  return { ground, well, ink, gray, accent, muted, t, second: (s, font = 15, o = {}) => t(s, font, "regular", { color: gray, ...o }),
    main: (label, action, args, o = {}) => Button({ action, args }, pill(label, ground, { height: 40, padding: { horizontal: 16 }, background: ink, ...o })),
    quiet: (label, action, args, o = {}) => Button({ action, args }, pill(label, ink, { height: 32, padding: { horizontal: 12 }, border: { color: { color: ink, opacity: 0.2 }, width: 1 }, ...o })),
    round: (icon, label, action, args, o = {}) => Button({ action, args }, Icon(icon, { label, font: 17, color: gray, width: 32, height: 32, ...o })),
    tile: (name, o = {}) => Icon(name, { font: 20, color: accent, width: 36, height: 36, background: well, cornerRadius: 12, ...o }),
    hero: (label, value, font = 34, o = {}) => VStack({ align: "leading", spacing: 2 }, t(label, 15, "regular", { color: gray }), t(value, font, "bold", { contentTransition: "numericText", accentable: true, ...o })),
    pair: (title, line, font = 15, o = {}) => VStack({ align: "leading", spacing: font > 13 ? 6 : 4, maxWidth: "infinity", frameAlign: "leading" }, t(title, font, "semibold", o), line ? t(line, font, "regular", { color: gray, ...o }) : null),
    chip: (value, font = 15, o = {}) => t(value, font, "bold", { color: ground, background: accent, cornerRadius: 10, height: 36, padding: { horizontal: 8 }, ...o }),
    box: (o, ...kids) => VStack({ align: "leading", spacing: 6, padding: 12, background: well, cornerRadius: 16, ...o }, kids),
    root: { containerBackground: { linear: [ground, ground] }, tint: accent, color: ink, lineGap: 3, padding: 4, ...FULL } }; };

// DATES, from start.js, as they are
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });

// The look of the app: white card, dark ink, gray meta, pitch green. Dark: the app's dark card.
const P = (light, dark) => ({ light, dark }), LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const PITCH = "#0A7A3D", WHITE = "#FFFFFF", LINE = { color: WHITE, opacity: 0.3 };
const S = system({ ground: P("#FFFFFF", "#1B1F24"), well: P("#F4F5F7", "#23282E"), ink: P("#14171A", "#F2F4F6"), gray: P("#5B646E", "#98A2AD"), accent: P("#0A7A3D", "#45D284"), muted: P("#5B646EB3", "#98A2ADB3") });
const { t, second, round, root: base } = S;

// Club names get shorter only when the whole line does not fit: "RSC Anderlecht" becomes "Anderlecht".
const short = s => s.replace(/^(AFC|FC|SC|RSC|KRC|KV|SV|AC|AS|SL|SK|NK|GNK|CF|CD|US|SS) | (FC|VV|CF|SC|AFC)$/g, "").trim() || s;
const naam = (m, max) => { const vol = m.a ? m.h + " – " + m.a : m.h; return vol.length <= max || !m.a ? vol : short(m.h) + " – " + short(m.a); };
const when = m => sayDay(m.day, LOC, { weekday: "short", day: "numeric", month: "short" });
const left = n => (n === 0 ? "Vandaag" : n === 1 ? "Morgen" : "Nog " + n + " dagen");
const join = (...p) => p.filter(Boolean).join(" · ");

// The motif: the center circle and halfway line of a pitch, as on the app icon. The circle holds the days to the next match.
const sign = (m, w, h, d, o = {}) => {
  const n = m.n, a = (w - d) / 2 / w, b = (w + d) / 2 / w, y = ((h - d - 20) / 2 + d / 2) / h, foot = n === 0 ? "vandaag" : n === 1 ? "dag" : "dagen";
  return ZStack({ width: w, height: h, background: PITCH, cornerRadius: 16, ...o },
    Path({ d: [["M", 0, y], ["L", a, y], ["M", b, y], ["L", 1, y]], stroke: LINE, lineWidth: 3, width: w, height: h }),
    VStack({ spacing: 4 }, ZStack({ width: d, height: d }, Circle({ stroke: LINE, lineWidth: 3, width: d, height: d }),
      n === 0 ? Icon("soccer-ball", { font: 28, style: "fill", color: WHITE, label: "Speeldag" })
        : t(n, n > 99 ? 20 : n > 9 ? 28 : 34, "bold", { color: WHITE, contentTransition: "numericText", accentable: true })),
      t(foot, 13, "semibold", { color: WHITE })));
};

widget = {
  layout: 2,
  initialState: { matches: null, at: 0 },
  refreshMinutes: 360,
  async load(ctx) {
    const get = async file => { const r = await fetch(SRC + file); if (!r.ok) throw new Error("HTTP " + r.status + " for " + file + ": " + (await r.text()).slice(0, 200)); return r.json(); };
    const [sel, buurt] = await Promise.all([get("tm_selectie.json"), get("in_de_buurt.json").catch(() => null)]);
    if (!Array.isArray(sel)) throw new Error("tm_selectie.json is no list");
    const today = dayOf(ctx.now, ctx.timeZone), info = {}, comp = buurt?.competities || {};
    for (const w of buurt?.wedstrijden || []) info[w.id] = w;
    // The nightly list of In de buurt knows a moved date and the kick-off; the selection keeps the date of the day it was added.
    ctx.state.matches = sel.filter(x => x && x.label).map(x => {
      const w = info[x.match_id] || {}, [h, a = ""] = String(x.label).split(" - ");
      return { id: x.match_id, h: h.trim(), a: a.trim(), d: w.d || x.date, t: w.t || null, c: comp[w.c]?.naam || null };
    }).filter(m => dayOf(m.d, ctx.timeZone) >= today).sort((p, q) => (p.d + (p.t || "99")).localeCompare(q.d + (q.t || "99"))).slice(0, 40);
    ctx.state.at = ctx.now;
  },
  timeline(ctx) { return midnights(ctx.now); },   // the count of days goes down at midnight
  relevantNow(ctx) { const today = dayOf(ctx.now, ctx.timeZone); return (ctx.state.matches || []).some(m => dayOf(m.d, "UTC") === today); },
  actions: { async refresh(ctx) { await widget.load(ctx); } },
  leftOut: { small: ["refresh"] },
  render(ctx) {
    const f = ctx.family, W = ctx.width, H = ctx.height, today = dayOf(ctx.now, ctx.timeZone), wide = f !== "small";
    const all = (ctx.state.matches || []).map(m => ({ ...m, day: dayOf(m.d, "UTC") })).map(m => ({ ...m, n: m.day - today })).filter(m => m.n >= 0);
    const refresh = round("arrow-clockwise", "Vernieuwen", "refresh", {}, { frameAlign: "trailing" });
    const list = (title, font, rows) => {
      const L = List({ id: "duels", spacing: 0 }, Header({ height: 32, padding: wide ? { trailing: 36 } : 0 }, t(title, font, "semibold", { ...LEFT, minScale: 0.8 })), rows);
      return wide ? ZStack({ align: "topTrailing", ...FULL }, L, refresh) : L;
    };
    if (!all.length) return ZStack({ ...base, align: "topTrailing" },
      VStack({ spacing: 8, ...FULL }, Icon("soccer-ball", { font: 34, style: "duotone", color: S.ink, fill: PITCH }),
        t(ctx.state.matches ? "Geen wedstrijden gepland" : "Wedstrijden laden", 15, "semibold", { lineLimit: 2, textAlign: "center" })),
      wide ? refresh : null);
    const next = all[0], rest = all.slice(1), root = { ...base, spacing: 0, align: "leading" };

    // Small: 1 match a page, the teams and their day at the top, the days to go at the bottom.
    if (f === "small") return VStack(root, list("Volgende", 15, all.map(m => VStack({ align: "leading", spacing: 4, height: H - 72, ...LEFT },
      t(naam(m, 24), 15, "semibold", { lineLimit: 2, minScale: 0.85 }),
      second(m.t ? sayDay(m.day, LOC, { weekday: "short" }) + " " + m.t : when(m), 15),
      Spacer({ minLength: 0 }),
      t(left(m.n), 15, "bold", { color: S.accent, contentTransition: "numericText" })))));

    // Medium: the circle with the days to the next match, beside all matches in 2 rows a page.
    if (f === "medium") return HStack({ ...base, spacing: 12, align: "top" },
      sign(next, 88, H - 32, 60, { margin: { leading: -4, top: -4, bottom: -4 }, cornerRadius: "concentric" }),
      list(all.length + (all.length === 1 ? " duel" : " duels"), 15, all.map((m, i) => Link(TM(m.id), VStack({ align: "leading", spacing: 4, height: (H - 72) / 2, ...LEFT },
        t(naam(m, 26), 13, "semibold", { minScale: 0.8 }), second(join(when(m), m.t), 13, i ? {} : { color: S.accent }))))));

    // Large and extraLarge: the next match with its circle, then the matches after it. extraLarge adds the matches a month.
    const xl = f === "extraLarge", top = 82, ch = 96, block = xl ? 16 + 6 + ch + 12 : 0;
    const room = H - 40 - top - 12 - block - 32, rh = room / Math.max(1, Math.floor(room / 48));
    const row = m => Link(TM(m.id), HStack({ spacing: 10, height: rh, ...LEFT },
      VStack({ align: "leading", spacing: 4, ...LEFT }, t(naam(m, 31), 13, "semibold", { minScale: 0.8 }), second(join(when(m), m.c), 13, { minScale: 0.8 })),
      t(m.t || "00:00", 13, "semibold", { monospacedDigit: true, hidden: !m.t })));
    const first = partsOf(today), months = Array.from({ length: 6 }, (_, i) => {
      const y = first.year + Math.floor((first.month - 1 + i) / 12), mo = (first.month - 1 + i) % 12 + 1;
      return { x: sayDay(dayAt(y, mo, 1), LOC, { month: "short" }), y: all.filter(m => partsOf(m.day).year === y && partsOf(m.day).month === mo).length };
    });
    return VStack({ ...root, spacing: 12 },
      HStack({ spacing: 16, height: top }, sign(next, 88, top, 56, { margin: { leading: -4, top: -4 }, cornerRadius: "concentric" }),
        VStack({ align: "leading", spacing: 6, ...LEFT }, t(naam(next, 36), 17, "semibold", { lineLimit: 2 }), second(join(when(next), next.t), 15),
          next.c && naam(next, 36).length <= 18 ? second(next.c, 15) : null)),
      xl ? VStack({ align: "leading", spacing: 6, height: block - 12 }, second("Wedstrijden per maand", 13),
        Chart({ type: "bar", data: months, color: S.accent, barRadius: 4, highlight: 0, axisColor: S.gray, height: ch, maxWidth: "infinity" })) : null,
      rest.length ? list("Daarna nog " + rest.length, 17, rest.map(row))
        : ZStack({ ...FULL, align: "topTrailing" }, second("Daarna nog niets gepland", 15, { ...FULL, frameAlign: "center" }), refresh));
  },
};
