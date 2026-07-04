import { NextRequest, NextResponse } from "next/server";

const BACKEND = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/$/, "");

export async function POST(req: NextRequest) {
  const body = await req.json();

  let res: Response;
  try {
    res = await fetch(`${BACKEND}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    return NextResponse.json(
      { error: "The backend is not activated, please contact sahuekansh11@gmail.com if you want a demo!" },
      { status: 503 }
    );
  }

  if (!res.ok) {
    if (res.status === 404) {
      return NextResponse.json(
        { error: "The backend is not activated, please contact sahuekansh11@gmail.com if you want a demo!" },
        { status: 503 }
      );
    }
    const err = await res.text();
    return NextResponse.json({ error: err }, { status: res.status });
  }

  const data = await res.json();
  return NextResponse.json(data);
}
