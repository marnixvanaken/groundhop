// Reservelijn voor de kerstquiz (kerst/): als een telefoon de MQTT-servers niet
// kan bereiken, loopt het verkeer hierlangs. Alleen in het geheugen, versleuteld
// door de browsers zelf, en na een uur vergeten.
//
// POST { k: kamer, tv: 1, t }  van de tv: bewaart de stand, geeft recente berichten van spelers
// POST { k: kamer, s }         van een telefoon: bewaart het bericht, geeft de stand

const kamers = globalThis.__kerstkamers || (globalThis.__kerstkamers = new Map());

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") return res.status(405).json({});
  let b = req.body;
  if (typeof b === "string") { try { b = JSON.parse(b); } catch (e) { b = null; } }
  const past = (x) => x === undefined || (typeof x === "string" && x.length < 40000);
  if (!b || !/^[0-9a-f]{20}$/.test(b.k || "") || !past(b.t) || !past(b.s)) return res.status(400).json({});
  const nu = Date.now();
  for (const [k, v] of kamers) if (nu - v.op > 3600e3) kamers.delete(k);
  if (!kamers.has(b.k) && kamers.size > 200) return res.status(503).json({});
  const kamer = kamers.get(b.k) || { t: null, s: [], op: nu };
  kamer.op = nu;
  kamer.s = kamer.s.filter((x) => nu - x[0] < 8000).slice(-300);
  kamers.set(b.k, kamer);
  if (b.tv) {
    if (b.t) kamer.t = b.t;
    return res.status(200).json({ m: kamer.s.map((x) => x[1]) });
  }
  if (b.s) kamer.s.push([nu, b.s]);
  return res.status(200).json({ m: kamer.t ? [kamer.t] : [] });
};
