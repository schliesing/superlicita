import { NextRequest, NextResponse } from "next/server";

export async function POST(request: NextRequest) {
  const apiUrl = process.env.LICITACORE_API_URL ?? "http://api:8000";
  const token = process.env.LICITACORE_INTERNAL_TOKEN;
  if (!token) {
    return NextResponse.json({ detail: "Token interno não configurado no servidor web." }, { status: 503 });
  }
  try {
    const response = await fetch(`${apiUrl}/api/v1/opportunities/pncp/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Internal-Token": token },
      body: JSON.stringify(await request.json()),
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
