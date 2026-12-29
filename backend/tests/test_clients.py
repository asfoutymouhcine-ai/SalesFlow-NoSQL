import mongomock
import pytest
from fastapi.testclient import TestClient

from app.config.database import get_db
from app.main import app
from seed_clients import inserer


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("MONGODB_TRANSACTIONS", "false")
    base = mongomock.MongoClient().salesflow
    app.dependency_overrides[get_db] = lambda: base
    yield base
    app.dependency_overrides.clear()


@pytest.fixture
def api(db):
    return TestClient(app)


def test_rg01_nom_obligatoire_email_facultatif(api):
    assert api.post("/clients", json={"nom": "Sara", "email": ""}).status_code == 201
    assert api.post("/clients", json={"nom": "   "}).status_code == 422
    assert api.post("/clients", json={}).status_code == 422
    assert api.post("/clients", json={"nom": "X", "email": "faux"}).status_code == 422


def test_recherche_et_modification(api, db):
    inserer(db)
    inserer(db)
    assert db.clients.count_documents({}) == 2
    assert [c["nom"] for c in api.get("/clients?q=sar").json()] == ["Sara"]
    assert api.get("/clients?q=.*").json() == []
    r = api.patch("/clients/C001", json={"email": "sara@example.com"})
    assert r.json() == {"_id": "C001", "nom": "Sara", "email": "sara@example.com"}
    assert api.patch("/clients/C001", json={"nom": None}).status_code == 422
    assert api.get("/clients/inconnu").status_code == 404


@pytest.mark.parametrize("statut", ["EN_ATTENTE", "CONFIRMEE", "PAYEE", "ANNULEE", "REMBOURSEE"])
def test_rg02_client_lie(api, db, statut):
    inserer(db)
    db.ventes.insert_one({"_id": "V001", "clientId": "C001", "statut": statut})
    assert api.delete("/clients/C001").status_code == 409


def test_suppression_et_file_sync(api, db):
    inserer(db)
    assert api.delete("/clients/C002").status_code == 204
    ops = [(o["operation"], o["version"]) for o in db.sync.find({"entiteId": "C002"})]
    assert ops == [("CREATE", 1), ("DELETE", 2)]
