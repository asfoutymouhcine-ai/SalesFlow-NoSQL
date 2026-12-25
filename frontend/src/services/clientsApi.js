const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function createClient(payload) {
  const res = await fetch(`${API_URL}/clients`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Erreur HTTP ${res.status}`);
  }
  return res.json();
}
