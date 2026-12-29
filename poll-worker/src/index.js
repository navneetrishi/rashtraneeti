/* The readers' vote on constituency pages. Cloudflare Worker with a D1 database; the pages call it from site/elections/e.js.
   GET  /seat?seat=uttar-pradesh/14   {counts:{NDA:3,...}}
   GET  /state?state=uttar-pradesh    {seats:{"14":{NDA:3,...}}}
   POST /vote {seat, choice, device}  saves or changes this device's vote and returns {counts}
   Stored: seat, choice, a random id made by the browser, and a one-way hash of the IP address that changes every day. No names, no raw IPs. */
// The choices of each state: the same as "vote" in LINEUPS, pipeline/elections.py.
const CHOICES = { "uttar-pradesh": ["NDA", "PDA", "BSP", "OTH"], punjab: ["AAP", "INC", "NDA", "PAN", "OTH"],
  uttarakhand: ["BJP", "INC", "UKD", "BSP", "OTH"], goa: ["NDA", "INC", "AAP", "OTH"], manipur: ["BJP", "INC", "NPP", "NPF", "KPA", "OTH"] };
const choices = seat => CHOICES[seat.split("/")[0]] || [];
const SEATS = { "uttar-pradesh": 403, punjab: 117, uttarakhand: 70, manipur: 60, goa: 40 };
const ORIGINS = ["https://www.newswalas.com", "https://newswalas.com"];
const PER_IP_SEAT = 20;   // new votes a day from one address in one seat; many phones share an address on mobile networks
const PER_IP_DAY = 200;

const seatOk = s => { const m = /^([a-z-]+)\/(\d{1,3})$/.exec(s || ""); return !!m && Object.hasOwn(SEATS, m[1]) && +m[2] >= 1 && +m[2] <= SEATS[m[1]] && String(+m[2]) === m[2]; };
async function hash(t) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].slice(0, 16).map(x => x.toString(16).padStart(2, "0")).join("");
}
async function counts(db, seat) {
  const { results } = await db.prepare("SELECT choice, n FROM tally WHERE seat = ?").bind(seat).all();
  return Object.fromEntries(choices(seat).map(c => [c, (results.find(r => r.choice === c) || { n: 0 }).n]));
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), origin = req.headers.get("Origin") || "";
    const allowed = ORIGINS.concat(env.EXTRA_ORIGIN || []).includes(origin);
    const head = { "Content-Type": "application/json", Vary: "Origin", ...(allowed ? { "Access-Control-Allow-Origin": origin } : {}) };
    const say = (o, status = 200, more = {}) => new Response(JSON.stringify(o), { status, headers: { ...head, ...more } });
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: { ...head, "Access-Control-Allow-Methods": "GET, POST", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400" } });

    if (req.method === "GET" && url.pathname === "/seat") {
      const seat = url.searchParams.get("seat");
      return seatOk(seat) ? say({ counts: await counts(env.DB, seat) }) : say({ error: "seat" }, 400);
    }
    if (req.method === "GET" && url.pathname === "/state") {
      const state = url.searchParams.get("state");
      if (!Object.hasOwn(SEATS, state || "")) return say({ error: "state" }, 400);
      const { results } = await env.DB.prepare("SELECT seat, choice, n FROM tally WHERE n > 0 AND seat >= ? AND seat < ?").bind(state + "/", state + "0").all();
      const seats = {};
      for (const r of results) (seats[r.seat.split("/")[1]] ||= {})[r.choice] = r.n;
      return say({ seats }, 200, { "Cache-Control": "public, max-age=60" });
    }
    if (req.method === "POST" && url.pathname === "/vote") {
      if (!allowed) return say({ error: "origin" }, 403);
      let b; try { b = await req.json(); } catch { return say({ error: "json" }, 400); }
      if (!b || !seatOk(b.seat) || !choices(b.seat).includes(b.choice) || typeof b.device !== "string" || !/^[0-9a-f-]{32,36}$/.test(b.device)) return say({ error: "input" }, 400);
      const day = new Date().toISOString().slice(0, 10);
      const ip = await hash(`${env.SALT}|${day}|${req.headers.get("CF-Connecting-IP") || ""}`);
      const had = await env.DB.prepare("SELECT 1 FROM votes WHERE seat = ? AND device = ?").bind(b.seat, b.device).first();
      if (!had) {
        const c = await env.DB.prepare("SELECT COUNT(*) AS d, COALESCE(SUM(seat = ?), 0) AS s FROM votes WHERE ip = ? AND day = ?").bind(b.seat, ip, day).first();
        if (c.s >= PER_IP_SEAT || c.d >= PER_IP_DAY) return say({ error: "limit" }, 429);
      }
      await env.DB.prepare("INSERT INTO votes (seat, device, choice, ip, day) VALUES (?1, ?2, ?3, ?4, ?5) ON CONFLICT (seat, device) DO UPDATE SET choice = ?3").bind(b.seat, b.device, b.choice, ip, day).run();
      return say({ counts: await counts(env.DB, b.seat) });
    }
    return say({ error: "not found" }, 404);
  },
};
