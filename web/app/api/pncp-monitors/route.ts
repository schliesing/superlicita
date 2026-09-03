import { NextRequest, NextResponse } from "next/server";

const endpoint = "/api/v1/opportunities/pncp/monitors";
const validId = (value: unknown): value is string =>
  typeof value === "string" && /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);

async function proxy(path: string, method: string, body?: unknown) {
  const apiUrl = process.env.LICITACORE_API_URL ?? "http://api:8000";
  const token = process.env.LICITACORE_INTERNAL_TOKEN;
  if (!token) {
    return NextResponse.json({ detail: "Token interno não configurado." }, { status: 503 });
  }
  try {
    const response = await fetch(`${apiUrl}${path}`, {
      method,
      headers: { "Content-Type": "application/json", "X-Internal-Token": token },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
    });
    return new NextResponse(await response.text(), {
      status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") ?? "application/json" },
    });
  } catch {
    return NextResponse.json({ detail: "A API do LicitaCore não respondeu." }, { status: 502 });
  }
}

export async function GET(request: NextRequest) {
  const monitorId = request.nextUrl.searchParams.get("monitor_id");
  if (monitorId && !validId(monitorId)) {
    return NextResponse.json({ detail: "Identificador inválido." }, { status: 400 });
  }
  return proxy(monitorId ? `${endpoint}/${monitorId}/runs` : endpoint, "GET");
}

export async function POST(request: NextRequest) {
  const payload = await request.json();
  if (payload.action === "run") {
    if (!validId(payload.id)) return NextResponse.json({ detail: "Identificador inválido." }, { status: 400 });
    return proxy(`${endpoint}/${payload.id}/run`, "POST");
  }
  return proxy(endpoint, "POST", payload.monitor ?? payload);
}

export async function PATCH(request: NextRequest) {
  const payload = await request.json();
  if (!validId(payload.id)) return NextResponse.json({ detail: "Identificador inválido." }, { status: 400 });
  return proxy(`${endpoint}/${payload.id}`, "PATCH", { is_active: payload.is_active });
}
