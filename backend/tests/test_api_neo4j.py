import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import analyses_neo4j as routes


@pytest.fixture
def api(graphe, monkeypatch):
    tx, k = graphe
    # Réutiliser la transaction non validée, y compris pour les appels HTTP.
    monkeypatch.setitem(app.dependency_overrides, routes.transaction, lambda: tx)
    tx.run("""
        MATCH (pc:Produit {id:$k+'1'}), (m:Produit {id:$k+'2'})
        CREATE (r:Categorie {id:$k+'R', nom:'Informatique'}),
               (s:Categorie {id:$k+'B', nom:'Accessoires'}),
               (s)-[:SOUS_CATEGORIE_DE]->(r),
               (pc)-[:APPARTIENT_A]->(r), (m)-[:APPARTIENT_A]->(s)
    """, k=k).consume()
    with TestClient(app) as client:
        yield client, tx, k


def test_recommandations_et_associations(api):
    client, tx, k = api
    url = "/recommandations/" + k
    racine = {"categorieId": k+"R"}
    sous = {"sousCategorieId": k+"B"}
    assert client.get(url+"S", params=racine | sous).json() == [
        {"produitId": k+"2", "nom": "Souris", "score": 1}
    ]
    assert client.get(url+"A").json() == []
    paires = "/analyses/associations"
    assert client.get(paires, params=sous).json() == []
    assert client.get(paires, params=racine).json() == [
        {"produitA": k+"1", "produitB": k+"2", "nbClients": 1}
    ]
    # Deux voisins soutiennent la souris, un seul soutient le clavier.
    tx.run("""
        MATCH (a:Client {id:$k+'A'}), (pc:Produit {id:$k+'1'}), (m:Produit {id:$k+'2'})
        CREATE (b:Client {id:$k+'T', nom:'Tariq'}),
               (b)-[:ACHETE {quantiteTotale:1,dateDernierAchat:date()}]->(pc),
               (b)-[:ACHETE {quantiteTotale:1,dateDernierAchat:date()}]->(m),
               (a)-[:ACHETE {quantiteTotale:1,dateDernierAchat:date()}]->
                   (:Produit {id:$k+'0',nom:'Clavier'})
    """, k=k).consume()
    assert [r["score"] for r in client.get(url+"S").json()] == [2, 1]
    assert client.get(paires, params=racine).json()[0]["nbClients"] == 2
    analyse = client.get("/analyses/clients/"+k+"A", params=racine).json()
    voisin, = analyse["clientsSimilaires"]
    assert sorted(voisin.pop("produitsCommuns")) == [k+"1", k+"2"]
    assert voisin == {"clientId": k+"T", "nom":"Tariq", "nbProduitsCommuns":2}


def test_options(api):
    client, _, k = api
    data = client.get("/analyses/options").json()
    assert {"id": k+"S", "nom": "Sara"} in data["clients"]
    assert {"id": k+"2", "nom": "Souris"} in data["produits"]
    assert {"id": k+"B", "nom": "Accessoires", "parentId": k+"R"} in data["categories"]


def test_categories_et_historique(api):
    client, tx, k = api
    url = "/analyses/clients/"+k+"A"
    assert len(client.get(url).json()["categories"]) == 2
    data = client.get(url, params={"sousCategorieId": k+"B"}).json()
    assert data["categories"] == [{
        "categorieId": k+"R", "categorie": "Informatique",
        "sousCategorieId": k+"B", "sousCategorie": "Accessoires", "quantiteTotale": 2,
    }]
    vente, = data["historique"]
    assert vente["montant"] == "4300.00"
    assert sorted(l["prixUnitaire"] for l in vente["lignes"]) == ["150.00", "4000.00"]
    tx.run("""
        MATCH (a:Client {id:$k+'A'})-[r:ACHETE]->(:Produit),
              (a)-[:EFFECTUE]->(v:Vente)
        SET v.statut='Remboursée', v.montantRembourse=v.montant DELETE r
    """, k=k).consume()
    data = client.get(url).json()
    assert data["categories"] == []
    assert data["historique"][0]["statut"] == "Remboursée"
    assert data["historique"][0]["montantRembourse"] == "4300.00"


def test_identifiants(api):
    client, _, k = api
    url = "/analyses/associations"
    assert client.get("/recommandations/"+k).status_code == 404
    assert client.get("/analyses/clients/"+k).status_code == 404
    assert client.get(url, params={"categorieId": k}).status_code == 404
    assert client.get(url, params={"categorieId": ""}).status_code == 422
    assert client.get(url, params={"sousCategorieId": k+"R"}).status_code == 422
    assert client.get("/recommandations/%20").status_code == 422


def test_port_neo4j_indisponible(monkeypatch):
    import socket

    # Un port local réservé sans écoute provoque un vrai refus de connexion Bolt.
    with socket.socket() as port, TestClient(app) as client:
        port.bind(("127.0.0.1", 0))
        monkeypatch.setenv("NEO4J_URI", f"bolt://127.0.0.1:{port.getsockname()[1]}")
        assert client.get("/analyses/options").status_code == 503
        assert client.get("/health").status_code == 200


def test_indisponibilite_et_documentation(monkeypatch):
    # Simuler une panne sans arrêter l'instance partagée.
    def panne():
        raise ConnectionError()

    monkeypatch.setattr(routes, "neo4j_session", panne)
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert "SwaggerUIBundle" in client.get("/docs").text
        paths = client.get("/openapi.json").json()["paths"]
        for path in ("/recommandations/{clientId}", "/analyses/associations",
                     "/analyses/clients/{clientId}"):
            route = paths[path]["get"]
            assert {"200", "404", "422", "503"} <= route["responses"].keys()
            assert {"categorieId", "sousCategorieId"} <= {p["name"] for p in route["parameters"]}
            assert client.get(path.format(clientId="C1")).status_code == 503
