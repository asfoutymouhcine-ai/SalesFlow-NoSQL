from datetime import datetime, timezone

import mongomock
import pytest
from fastapi.testclient import TestClient

from app.config.database import get_db
from app.main import app


@pytest.fixture
def api():
    db = mongomock.MongoClient(tz_aware=True).salesflow
    for i, (statut, jour) in enumerate(
        [("PAYEE", (2027, 1, 10)), ("REMBOURSEE", (2027, 1, 31)), ("PAYEE", (2027, 2, 1))]
    ):
        db.ventes.insert_one(
            {"_id": f"V{i}", "statut": statut, "date": datetime(*jour, 15, tzinfo=timezone.utc)}
        )
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_compte_par_statut(api):
    r = api.get("/statistiques").json()
    assert r["source"] == "MongoDB"
    assert r["ventesParStatut"] == {
        "EN_ATTENTE": 0, "CONFIRMEE": 0, "PAYEE": 2, "ANNULEE": 0, "REMBOURSEE": 1
    }


def test_periode_jour_de_fin_inclus(api):
    r = api.get("/statistiques?debut=2027-01-01&fin=2027-01-31").json()
    assert (r["ventesParStatut"]["PAYEE"], r["ventesParStatut"]["REMBOURSEE"]) == (1, 1)


def test_periode_inversee(api):
    assert api.get("/statistiques?debut=2027-02-01&fin=2027-01-01").status_code == 422
