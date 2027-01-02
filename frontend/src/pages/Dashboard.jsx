import React, { useState } from "react";
import { useAnalyse } from "../services/analyses";

function Select({ label, items, value, change, placeholder }) {
  return <label>{label}
    <select value={value} disabled={!items.length} onChange={e => change(e.target.value)}>
      {placeholder && <option value="">{placeholder}</option>}
      {items.map(item => <option key={item.id} value={item.id}>
        {item.nom ? item.nom + " · " + item.id : item.id}
      </option>)}
    </select>
  </label>;
}

function Panel({ title, hint, state, rows, empty, children }) {
  return <section aria-busy={!!state.loading}>
    <h2>{title}</h2><p>{hint}</p>
    {state.error ? <p role="alert">{state.error}</p> :
      state.loading ? <p role="status">Chargement…</p> :
      !rows?.length ? <p className="empty">{empty}</p> :
      <ul>{rows.map(children)}</ul>}
  </section>;
}

function Sales({ sale, product }) {
  const date = new Date(sale.date);
  return <li><details>
    <summary>{sale.id} · {Number.isNaN(+date) ? sale.date : date.toLocaleDateString("fr-FR")}
      <span className="status">{sale.statut}</span> <strong>{sale.montant} DH</strong>
    </summary>
    {sale.lignes.map((line, index) => <p key={index}>{product(line.produitId)} · {line.quantite} × {line.prixUnitaire} DH</p>)}
  </details></li>;
}

export default function Dashboard() {
  const [client, setClient] = useState("");
  const [category, setCategory] = useState("");
  const [sub, setSub] = useState("");
  const [refresh, setRefresh] = useState(0);
  const options = useAnalyse("/analyses/options", refresh);
  const { clients = [], categories = [], produits = [] } = options.data || {};
  const roots = categories.filter(c => !c.parentId);
  const children = categories.filter(c => c.parentId === category);
  const id = clients.some(c => c.id === client) ? client : clients[0]?.id;
  const root = roots.some(c => c.id === category) ? category : "";
  const child = root && children.some(c => c.id === sub) ? sub : "";
  const params = new URLSearchParams();
  if (root) params.set("categorieId", root);
  if (child) params.set("sousCategorieId", child);
  const query = params.size ? "?" + params : "";
  const suffix = encodeURIComponent(id || "") + query;
  const rec = useAnalyse(id && "/recommandations/" + suffix, refresh);
  const profile = useAnalyse(id && "/analyses/clients/" + suffix, refresh);
  const pairs = useAnalyse(options.data && "/analyses/associations" + query, refresh);
  const names = new Map(produits.map(p => [p.id, p.nom]));
  const product = key => names.get(key) || key;
  const noClient = "Aucun client disponible dans Neo4j.";

  return <>
    <header><div><b><i aria-hidden="true">↗</i> SalesFlow</b><span>Analyses Neo4j</span></div></header>
    <main>
      <div className="heading"><div><h1>Tableau de bord</h1>
        <p>Neo4j · Toutes les périodes synchronisées</p></div>
        <button onClick={() => setRefresh(n => n + 1)}>↻ Actualiser</button>
      </div>
      {options.loading ? <p role="status">Chargement des filtres…</p> :
       options.error ? <p role="alert">{options.error}</p> : <>
        <div className="filters">
          <Select label="Client" items={clients} value={id || ""} change={setClient}
            placeholder={clients.length ? null : "Aucun client"} />
          <Select label="Catégorie" items={roots} value={root} placeholder="Toutes les catégories"
            change={value => { setCategory(value); setSub(""); }} />
          <Select label="Sous-catégorie" items={children} value={child} change={setSub}
            placeholder={root ? "Toutes les sous-catégories" : "Sélectionnez une catégorie"} />
        </div>
        <div className="grid">
          <Panel title="Recommandations" hint="Score par nombre de clients distincts"
            state={rec} rows={rec.data} empty={id ? "Aucune recommandation disponible." : noClient}>
            {r => <li key={r.produitId}><strong>{r.nom}</strong><span>Score · {r.score}</span></li>}
          </Panel>
          <Panel title="Produits achetés ensemble" hint="Tous les clients · ventes distinctes incluses"
            state={pairs} rows={pairs.data} empty="Aucune paire pour ces filtres.">
            {r => <li key={JSON.stringify([r.produitA,r.produitB])}>
              <strong>{product(r.produitA)} + {product(r.produitB)}</strong>
              <span>{r.nbClients} client{r.nbClients > 1 && "s"}</span></li>}
          </Panel>
          <Panel title="Clients similaires" hint="Au moins deux produits en commun"
            state={profile} rows={profile.data?.clientsSimilaires} empty={id ? "Aucun client similaire." : noClient}>
            {r => <li key={r.clientId}><div><strong>{r.nom}</strong>
              <p>{r.produitsCommuns.map(product).join(", ")}</p></div><span>{r.nbProduitsCommuns} produits</span></li>}
          </Panel>
          <Panel title="Historique des ventes" hint="Ouvrez une vente pour consulter ses lignes"
            state={profile} rows={profile.data?.historique} empty={id ? "Aucune vente pour ces filtres." : noClient}>
            {sale => <Sales key={sale.id} sale={sale} product={product} />}
          </Panel>
          <Panel title="Achats par catégorie" hint="Quantités issues des ventes payées"
            state={profile} rows={profile.data?.categories} empty={id ? "Aucun achat classé." : noClient}>
            {r => <li key={JSON.stringify([r.categorieId, r.sousCategorieId])}>
              <strong>{[r.categorie, r.sousCategorie].filter(Boolean).join(" / ")}</strong>
              <span>{r.quantiteTotale} unité{r.quantiteTotale > 1 && "s"}</span>
            </li>}
          </Panel>
        </div>
      </>}
    </main>
  </>;
}
