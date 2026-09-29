import { NextRequest } from "next/server";

const allowedRoots = new Set([
  "artifacts",
  "documents",
  "dossiers",
  "government",
  "planning",
  "procurements",
  "research",
  "search",
  "sources",
  "super-iago",
]);

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  if (!path.length || !allowedRoots.has(path[0])) {
    return Response.json({ detail: "Rota não permitida." }, { status: 404 });
  }
  const api = process.env.LICITACORE_API_URL ?? "http://api:8000";
  const token = process.env.LICITACORE_INTERNAL_TOKEN;
  if (!token) return Response.json({ detail: "Token interno ausente." }, { status: 503 });
  const target = new URL(`/api/v1/${path.map(encodeURIComponent).join("/")}`, api);
  request.nextUrl.searchParams.forEach((value, key) => target.searchParams.append(key, value));
  const headers = new Headers({ "X-Internal-Token": token });
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("Content-Type", contentType);
  const method = request.method;
  const upstream = await fetch(target, {
    method,
    headers,
    body: method === "GET" || method === "HEAD" ? undefined : await request.arrayBuffer(),
    cache: "no-store",
  });
  const responseHeaders = new Headers();
  for (const name of ["content-type", "content-disposition", "x-tts-engine"]) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
}

export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;
