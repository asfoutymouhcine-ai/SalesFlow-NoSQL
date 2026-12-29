import { useEffect, useState } from "react";
import { deleteClient, searchClients, updateClient } from "../services/clientsApi";

export default function ClientSearch({ version }) {
  const [q, setQ] = useState("");
  const [clients, setClients] = useState([]);
  const [edition, setEdition] = useState(null);
  const [message, setMessage] = useState("");
  const [aSupprimer, setASupprimer] = useState(null);

  async function charger(texte) {
    try {
      const resultat = await searchClients(texte);
      setClients(resultat);
      setMessage(resultat.length ? "" : "Aucun client trouvé.");
    } catch (err) {
      setClients([]);
      setMessage(err.message);
    }
  }

  // Recharge la liste au démarrage et après chaque création
  useEffect(() => {
    charger(q);
  }, [version]);

  function rechercher(e) {
    e.preventDefault();
    setEdition(null);
    charger(q);
  }

  async function enregistrer(e) {
    e.preventDefault();
    try {
      const modifie = await updateClient(edition._id, { nom: edition.nom, email: edition.email });
      setClients((liste) => liste.map((c) => (c._id === modifie._id ? modifie : c)));
      setEdition(null);
      setMessage(`Client ${modifie.nom} modifié.`);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function supprimer(client) {
    if (aSupprimer !== client._id) {
      setASupprimer(client._id); // premier clic : demander confirmation
      return;
    }
    setASupprimer(null);
    try {
      await deleteClient(client._id);
      setClients((liste) => liste.filter((c) => c._id !== client._id));
      setEdition(null);
      setMessage(`Client ${client.nom} supprimé.`);
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <section>
      <h2>Rechercher un client</h2>
      <form onSubmit={rechercher}>
        <input placeholder="Nom à chercher" value={q} onChange={(e) => setQ(e.target.value)} />
        <button type="submit">Rechercher</button>
      </form>

      {message && <p>{message}</p>}

      <ul>
        {clients.map((c) => (
          <li key={c._id}>
            {c.nom} ({c.email || "sans e-mail"}){" "}
            <button type="button" onClick={() => setEdition({ ...c, email: c.email || "" })}>
              Modifier
            </button>{" "}
            <button type="button" onClick={() => supprimer(c)}>
              {aSupprimer === c._id ? "Confirmer la suppression" : "Supprimer"}
            </button>
          </li>
        ))}
      </ul>

      {edition && (
        <form onSubmit={enregistrer}>
          <h3>Modifier la fiche</h3>
          <input
            placeholder="Nom"
            required
            value={edition.nom}
            onChange={(e) => setEdition({ ...edition, nom: e.target.value })}
          />
          <input
            type="email"
            placeholder="Email (facultatif)"
            value={edition.email}
            onChange={(e) => setEdition({ ...edition, email: e.target.value })}
          />
          <button type="submit">Enregistrer</button>
          <button type="button" onClick={() => setEdition(null)}>Annuler</button>
        </form>
      )}
    </section>
  );
}
