"""Requêtes de lecture. ACHETE résume uniquement les ventes payées (RG13)."""

RECOMMANDATIONS = """
MATCH (c:Client {id: $clientId})-[:ACHETE]->(:Produit)<-[:ACHETE]-(autre:Client)
WHERE autre <> c
// Un voisin peut partager plusieurs produits avec le client.
WITH DISTINCT c, autre
MATCH (autre)-[:ACHETE]->(p:Produit)
WHERE NOT EXISTS { MATCH (c)-[:ACHETE]->(p) }
// filtre:proposition
RETURN p.id AS produitId, p.nom AS nom, count(DISTINCT autre) AS score
ORDER BY score DESC, produitId
"""

PAIRES_PRODUITS = """
// Les achats peuvent provenir de ventes différentes. Passer minClients = 1
// pour toutes les paires. L'ordre des identifiants élimine les paires inverses.
MATCH (a:Produit)<-[:ACHETE]-(c:Client)-[:ACHETE]->(b:Produit)
WHERE a.id < b.id
// filtre:paire
WITH a, b, count(DISTINCT c) AS nbClients
WHERE nbClients >= $minClients
RETURN a.id AS produitA, b.id AS produitB, nbClients
ORDER BY nbClients DESC, produitA, produitB
"""

CLIENTS_SIMILAIRES = """
MATCH (c:Client {id: $clientId})-[:ACHETE]->(p:Produit)<-[:ACHETE]-(autre:Client)
WHERE autre <> c
// filtre:commun
// Plusieurs unités du même produit ne suffisent pas.
WITH autre, collect(DISTINCT p.id) AS produitsCommuns
WITH autre, produitsCommuns, size(produitsCommuns) AS nbProduitsCommuns
WHERE nbProduitsCommuns >= 2
RETURN autre.id AS clientId, autre.nom AS nom, nbProduitsCommuns, produitsCommuns
ORDER BY nbProduitsCommuns DESC, clientId
"""

OPTIONS = """
// Les listes indépendantes évitent un produit cartésien entre les trois labels.
MATCH (c:Client) WITH c ORDER BY c.nom, c.id
WITH collect(c {.id, .nom}) AS clients
OPTIONAL MATCH (p:Produit)
WITH clients, collect(p {.id, .nom}) AS produits
OPTIONAL MATCH (cat:Categorie)
OPTIONAL MATCH (cat)-[:SOUS_CATEGORIE_DE]->(parent:Categorie)
WITH clients, produits, cat, parent ORDER BY cat.nom, cat.id
RETURN clients, produits, collect(cat {.id, .nom, parentId:parent.id}) AS categories
"""

HISTORIQUE = """
// EFFECTUE conserve tous les statuts, même après remboursement.
MATCH (:Client {id: $clientId})-[:EFFECTUE]->(v:Vente)
// filtre:vente
OPTIONAL MATCH (v)-[ligne:CONTIENT]->(p:Produit)
// Le prix historique en centimes vient de la ligne, jamais du catalogue.
WITH v, collect(p {produitId: p.id, quantite: ligne.quantite,
                   prixUnitaire: ligne.prixUnitaire}) AS lignes
RETURN v {.*, lignes: lignes} AS vente
ORDER BY v.date DESC, v.id
"""

CATEGORIES = """
MATCH (:Client {id: $clientId})-[achat:ACHETE]->(:Produit)-[:APPARTIENT_A]->(cat:Categorie)
OPTIONAL MATCH (cat)-[:SOUS_CATEGORIE_DE]->(parent:Categorie)
WITH achat, coalesce(parent, cat) AS racine,
     CASE WHEN parent IS NOT NULL THEN cat END AS sous
WHERE ($categorieId IS NULL OR racine.id = $categorieId)
  AND ($sousCategorieId IS NULL OR sous.id = $sousCategorieId)
RETURN racine.id AS categorieId, racine.nom AS categorie,
       sous.id AS sousCategorieId, sous.nom AS sousCategorie,
       sum(achat.quantiteTotale) AS quantiteTotale
ORDER BY categorieId, sousCategorieId
"""

# Le niveau choisi est soit la racine, soit l'un de ses enfants.
# Seuls des fragments fixes entrent dans le texte Cypher. Les valeurs restent liées.
_CLASSEMENT = """
EXISTS {
    MATCH (PRODUIT)-[:APPARTIENT_A]->(niveau:Categorie)
    WHERE ($sousCategorieId IS NULL OR niveau.id = $sousCategorieId)
      AND ($categorieId IS NULL OR niveau.id = $categorieId OR
           EXISTS { MATCH (niveau)-[:SOUS_CATEGORIE_DE]->(:Categorie {id:$categorieId}) })
}
"""


def avec_classement(requete):
    """Conserver les requêtes sans paramètres de classement pour les appels directs."""
    produit = _CLASSEMENT.replace("PRODUIT", "p")
    paire = " AND ".join(_CLASSEMENT.replace("PRODUIT", var) for var in ("a", "b"))
    # Filtrer la vente avant de lire ses lignes préserve son montant et son détail.
    vente = "WHERE EXISTS { MATCH (v)-[:CONTIENT]->(p:Produit) WHERE " + produit + " }"
    return (requete.replace("// filtre:proposition", "AND " + produit)
            .replace("// filtre:commun", "AND " + produit)
            .replace("// filtre:paire", "AND " + paire)
            .replace("// filtre:vente", vente))


VERIFIER_IDS = """
OPTIONAL MATCH (c:Client {id:$clientId})
OPTIONAL MATCH (cat:Categorie {id:$categorieId})
OPTIONAL MATCH (s:Categorie {id:$sousCategorieId})
RETURN ($clientId IS NULL OR c IS NOT NULL) AND
       ($categorieId IS NULL OR cat IS NOT NULL) AND
       ($sousCategorieId IS NULL OR s IS NOT NULL) AS connus,
       NOT EXISTS { MATCH (cat)-[:SOUS_CATEGORIE_DE]->() } AND
       (s IS NULL OR EXISTS {
           MATCH (s)-[:SOUS_CATEGORIE_DE]->(racine:Categorie)
           WHERE cat IS NULL OR racine = cat
       }) AS coherent
"""
