/**
 * Server-side proxy to the FastAPI backend.
 *
 * The browser calls `/api/<path>` (same-origin) and this handler forwards the
 * request to `${API_BASE_URL}/<path>`, injecting the `X-API-Key` header. This
 * keeps the API key server-side and sidesteps CORS entirely.
 */
import { NextRequest, NextResponse } from "next/server";

const API_BASE_URL = process.env.API_BASE_URL ?? "http://localhost:8077";
const API_KEY = process.env.API_KEY ?? "wt_dev_local_key";

async function forward(req: NextRequest, path: string[]) {
  const search = req.nextUrl.search;
  const target = `${API_BASE_URL}/${path.join("/")}${search}`;

  const headers: Record<string, string> = { "X-API-Key": API_KEY };
  const contentType = req.headers.get("content-type");
  if (contentType) headers["content-type"] = contentType;

  const hasBody = !["GET", "HEAD"].includes(req.method);
  const body = hasBody ? await req.text() : undefined;

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: req.method,
      headers,
      body: body && body.length ? body : undefined,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      { detail: "Backend unreachable. Is the Watch Tower API running?" },
      { status: 502 },
    );
  }

  // 204 / empty bodies
  if (upstream.status === 204) {
    return new NextResponse(null, { status: 204 });
  }

  const text = await upstream.text();
  return new NextResponse(text, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") ?? "application/json",
    },
  });
}

type Ctx = { params: Promise<{ path: string[] }> };

export async function GET(req: NextRequest, ctx: Ctx) {
  return forward(req, (await ctx.params).path);
}
export async function POST(req: NextRequest, ctx: Ctx) {
  return forward(req, (await ctx.params).path);
}
export async function PATCH(req: NextRequest, ctx: Ctx) {
  return forward(req, (await ctx.params).path);
}
export async function PUT(req: NextRequest, ctx: Ctx) {
  return forward(req, (await ctx.params).path);
}
export async function DELETE(req: NextRequest, ctx: Ctx) {
  return forward(req, (await ctx.params).path);
}
