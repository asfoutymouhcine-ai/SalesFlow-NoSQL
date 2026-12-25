import { useState } from "react";
import { createClient } from "../services/clientsApi";

export default function ClientForm({ onCreated }) {
  const [form, setForm] = useState({ code: "", nom: "", email: "", telephone: "" });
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
      setStatus({ loading: false, error: "", ok: `Client ${created.code || form.code} enregistré.` });
      setForm({ code: "", nom: "", email: "", telephone: "" });
      onCreated?.(created);
    } catch (err) {
      setStatus({ loading: false, error: err.message, ok: "" });
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <input name="code" placeholder="Code (ex. C003)" value={form.code} onChange={handleChange} required />
      <input name="nom" placeholder="Nom complet" value={form.nom} onChange={handleChange} required />
      <input name="email" type="email" placeholder="Email" value={form.email} onChange={handleChange} />
      <input name="telephone" placeholder="Téléphone" value={form.telephone} onChange={handleChange} />
      <button type="submit" disabled={status.loading}>
        {status.loading ? "Envoi..." : "Enregistrer le client"}
      </button>
      {status.error && <p role="alert">{status.error}</p>}
      {status.ok && <p>{status.ok}</p>}
    </form>
  );
}
