import { NextResponse, type NextRequest } from "next/server";
import { SESSION_COOKIE_NAME, setSessionCookie, verifySession } from "@/lib/auth";

export async function POST(request: NextRequest): Promise<NextResponse> {
  const token = request.cookies.get(SESSION_COOKIE_NAME)?.value;
  if (!token || !(await verifySession(token))) {
    return NextResponse.json({ ok: false }, { status: 401 });
  }

  const response = NextResponse.json({ ok: true });
  setSessionCookie(response, "", 0);
  return response;
}
