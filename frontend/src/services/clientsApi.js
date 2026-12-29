const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function appeler(chemin, options) {
  const res = await fetch(`${API_URL}${chemin}`, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    // FastAPI renvoie un texte, sauf pour une erreur 422 (liste)
    if (res.status === 422) throw new Error("Saisie invalide : vérifiez le nom et l’adresse e-mail.");
    throw new Error(err.detail || `Erreur HTTP ${res.status}`);
  }
  // 204 : suppression réussie, réponse vide
  return res.status === 204 ? null : res.json();
}

const json = (method, donnees) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(donnees),
});

export const createClient = (donnees) => appeler("/clients", json("POST", donnees));

export const searchClients = (q) => appeler(`/clients?q=${encodeURIComponent(q)}`);

export const updateClient = (id, donnees) =>
  appeler(`/clients/${encodeURIComponent(id)}`, json("PATCH", donnees));

export const deleteClient = (id) =>
  appeler(`/clients/${encodeURIComponent(id)}`, { method: "DELETE" });
