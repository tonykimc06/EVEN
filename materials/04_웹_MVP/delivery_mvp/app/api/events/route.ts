import { env } from "cloudflare:workers";

type EventPayload = { userId: string; eventName: string; source?: string; data?: Record<string, unknown> };

async function init() {
  await env.DB.batch([
    env.DB.prepare(`CREATE TABLE IF NOT EXISTS funnel_events (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, event_name TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'direct', payload TEXT, created_at TEXT NOT NULL DEFAULT (datetime('now')))`),
    env.DB.prepare(`CREATE INDEX IF NOT EXISTS idx_funnel_events_date_name ON funnel_events(created_at, event_name)`),
    env.DB.prepare(`CREATE INDEX IF NOT EXISTS idx_funnel_events_source ON funnel_events(source)`),
  ]);
}

export async function POST(request: Request) {
  await init();
  const body = await request.json() as EventPayload;
  if (!body.userId || !body.eventName) return Response.json({ error: "invalid event" }, { status: 400 });
  await env.DB.prepare(`INSERT INTO funnel_events (user_id,event_name,source,payload) VALUES (?,?,?,?)`).bind(body.userId, body.eventName, body.source || "direct", JSON.stringify(body.data || {})).run();
  return Response.json({ ok: true });
}

export async function GET() {
  await init();
  const counts = await env.DB.prepare(`SELECT event_name, COUNT(DISTINCT user_id) count FROM funnel_events WHERE date(created_at)=date('now') GROUP BY event_name`).all();
  const sources = await env.DB.prepare(`SELECT source, COUNT(DISTINCT CASE WHEN event_name='landing_view' THEN user_id END) visitors, COUNT(DISTINCT CASE WHEN event_name='purchase_clicked' THEN user_id END) purchases, COUNT(DISTINCT CASE WHEN event_name='order_intent_completed' THEN user_id END) orders FROM funnel_events WHERE date(created_at)=date('now') GROUP BY source ORDER BY visitors DESC`).all();
  const interest = await env.DB.prepare(`SELECT event_name, payload, created_at FROM funnel_events WHERE event_name IN ('preorder_submitted','launch_interest_declined') ORDER BY created_at DESC LIMIT 50`).all();
  return Response.json({ counts: counts.results, sources: sources.results, interest: interest.results.map((row) => ({ type: row.event_name, ...JSON.parse(String(row.payload || '{}')), createdAt: row.created_at })) });
}
