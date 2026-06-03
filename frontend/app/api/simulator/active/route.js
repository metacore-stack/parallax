const getBackend = () => process.env.BACKEND_URL || process.env.NEXT_PUBLIC_BACKEND_URL || 'http://api:8000';

export async function GET() {
  const BACKEND = getBackend();
  try {
    const res = await fetch(`${BACKEND}/simulator/active`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(15000),
    });
    if (!res.ok) {
      throw new Error(`Backend returned status ${res.status}`);
    }
    const data = await res.json();
    return Response.json(data, { status: res.status });
  } catch (err) {
    console.error('Simulator active proxy error:', err.message);
    return Response.json({ error: 'backend_unavailable', detail: err.message }, { status: 503 });
  }
}
