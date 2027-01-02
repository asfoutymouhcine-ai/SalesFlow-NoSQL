from uuid import uuid4

import pytest

from app.config.neo4j import neo4j_session


@pytest.fixture
def graphe():
    # CREATE et les identifiants uniques isolent les données de chaque test.
    prefixe = uuid4().hex
    with neo4j_session() as session:
        tx = session.begin_transaction()
        try:
            tx.run("""
                CREATE (s:Client {id:$id+'S', nom:'Sara'}),
                       (a:Client {id:$id+'A', nom:'Amine'}),
                       (pc:Produit {id:$id+'1', nom:'PC'}),
                       (m:Produit {id:$id+'2', nom:'Souris'}),
                       (s)-[:EFFECTUE]->(v:Vente {id:$id+'V1', statut:'Payée',
                           date:date('2026-01-01'), montant:400000}),
                       (v)-[:CONTIENT {quantite:1, prixUnitaire:400000}]->(pc),
                       (a)-[:EFFECTUE]->(w:Vente {id:$id+'V2', statut:'Payée',
                           date:date('2026-01-02'), montant:430000}),
                       (w)-[:CONTIENT {quantite:1, prixUnitaire:400000}]->(pc),
                       (w)-[:CONTIENT {quantite:2, prixUnitaire:15000}]->(m)
                CREATE (s)-[:ACHETE {quantiteTotale:1, dateDernierAchat:v.date}]->(pc),
                       (a)-[:ACHETE {quantiteTotale:1, dateDernierAchat:w.date}]->(pc),
                       (a)-[:ACHETE {quantiteTotale:2, dateDernierAchat:w.date}]->(m)
            """, id=prefixe).consume()
            yield tx, prefixe
        finally:
            # Aucune validation, même si une assertion échoue.
            tx.rollback()
            assert session.run("""
                MATCH (n) WHERE (n:Client OR n:Produit OR n:Vente OR n:Categorie)
                AND n.id STARTS WITH $id RETURN count(n)
            """, id=prefixe).single()[0] == 0
