import { useState } from "react";
import { createClient } from "../services/clientsApi";

const VIDE = { nom: "", email: "" };

export default function ClientForm({ onCreated }) {
  const [form, setForm] = useState(VIDE);
  const [status, setStatus] = useState({ loading: false, error: "", ok: "" });

  function handleChange(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus({ loading: true, error: "", ok: "" });
    try {
      const created = await createClient(form);
      setStatus({ loading: false, error: "", ok: `Client ${created.nom} enregistré.` });
      setForm(VIDE);
      onCreated?.(created);
    } catch (err) {
      // Une erreur 422 de FastAPI renvoie une liste : le message serait illisible
      const message = err.message.includes("[object")
        ? "Saisie invalide : vérifiez le nom et l’adresse e-mail."
        : err.message;
      setStatus({ loading: false, error: message, ok: "" });
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <input name="nom" placeholder="Nom complet" value={form.nom} onChange={handleChange} required />
      <input name="email" type="email" placeholder="Email (facultatif)" value={form.email} onChange={handleChange} />
      <button type="submit" disabled={status.loading}>
        {status.loading ? "Envoi..." : "Enregistrer le client"}
      </button>
      {status.error && <p role="alert">{status.error}</p>}
      {status.ok && <p>{status.ok}</p>}
    </form>
  );
}
