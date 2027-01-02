from app.services.analyses_neo4j import (
    CLIENTS_SIMILAIRES, HISTORIQUE, PAIRES_PRODUITS, RECOMMANDATIONS,
)


def test_recommandation_et_remboursement(graphe):
    tx, cle = graphe
    sara = cle + "S"
    assert tx.run(RECOMMANDATIONS, clientId=sara).data() == [
        {"produitId": cle+"2", "nom": "Souris", "score": 1}
    ]
    assert tx.run(CLIENTS_SIMILAIRES, clientId=sara).data() == []
    # Simuler l'état du graphe après le remboursement intégral de V2.
    tx.run("""
        MATCH (a:Client {id:$id+'A'})-[:EFFECTUE]->(v:Vente {id:$id+'V2'})
        MATCH (a)-[r:ACHETE]->(:Produit)
        SET v.statut='Remboursée', v.dateRemboursement=date('2026-02-01'),
            v.montantRembourse=v.montant
        DELETE r
    """, id=cle).consume()
    assert tx.run(RECOMMANDATIONS, clientId=sara).data() == []
    vente = tx.run(HISTORIQUE, clientId=cle+"A").single(strict=True)["vente"]
    assert vente["statut"] == "Remboursée"
    assert len(vente["lignes"]) == 2
    assert {"produitId": cle+"2", "quantite": 2, "prixUnitaire": 15000} in vente["lignes"]


def test_paires_et_similarite(graphe):
    tx, cle = graphe
    # Sara achète la souris dans une seconde vente.
    tx.run("""
        MATCH (s:Client {id:$id+'S'}), (m:Produit {id:$id+'2'})
        CREATE (s)-[:EFFECTUE]->(v:Vente {id:$id+'V3', statut:'Payée',
                   date:date('2026-01-03'), montant:15000}),
               (v)-[:CONTIENT {quantite:1, prixUnitaire:15000}]->(m)
        CREATE (s)-[:ACHETE {quantiteTotale:1, dateDernierAchat:v.date}]->(m)
    """, id=cle).consume()
    sara = cle + "S"
    assert tx.run(RECOMMANDATIONS, clientId=sara).data() == []
    voisin = tx.run(CLIENTS_SIMILAIRES, clientId=sara).single(strict=True).data()
    assert sorted(voisin.pop("produitsCommuns")) == [cle+"1", cle+"2"]
    assert voisin == {"clientId": cle+"A", "nom": "Amine", "nbProduitsCommuns": 2}
    paires = tx.run(PAIRES_PRODUITS, minClients=1)
    assert [r.values() for r in paires if r["produitA"].startswith(cle)] == [
        [cle+"1", cle+"2", 2]
    ]
    ventes = tx.run(HISTORIQUE, clientId=sara)
    assert [r["vente"]["id"] for r in ventes] == [cle+"V3", cle+"V1"]
