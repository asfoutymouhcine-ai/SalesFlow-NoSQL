"""Utilise le MongoDB local, dans une base de test effacée après chaque test."""
from datetime import datetime, timezone

import pytest
from bson.decimal128 import Decimal128
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.config.database import get_db
from app.main import app


def jour(mois, j):
    return datetime(2027, mois, j, 12, tzinfo=timezone.utc)


@pytest.fixture
def api():
    client = MongoClient("mongodb://localhost:27017", tz_aware=True)
    db = client.salesflow_test_ca
    client.drop_database(db.name)
    db.ventes.insert_many(
        [
            {
                "_id": "V001", "statut": "PAYEE", "date": jour(1, 10),
                "montant": Decimal128("4000.00"), "datePaiement": jour(1, 10),
            },
            {
                "_id": "V002", "statut": "REMBOURSEE", "date": jour(1, 12),
                "montant": Decimal128("4300.00"), "datePaiement": jour(1, 12),
                "montantRembourse": Decimal128("4300.00"), "dateRemboursement": jour(2, 5),
            },
            {
                "_id": "V003", "statut": "EN_ATTENTE", "date": jour(2, 1),
                "montant": Decimal128("150.00"), "datePaiement": None,
            },
        ]
    )
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
    client.drop_database(db.name)


def test_ca_mensuel_du_cahier_des_charges(api):
    r = api.get("/statistiques").json()
    assert [(m["mois"], m["encaissements"], m["caNet"]) for m in r["caMensuel"]] == [
        ("2027-01", "8300.00", "8300.00"),
        ("2027-02", "0.00", "-4300.00"),
    ]
    assert r["totaux"] == {
        "encaissements": "8300.00", "remboursements": "4300.00", "caNet": "4000.00"
    }


def test_periode_appliquee_a_la_date_de_chaque_operation(api):
    r = api.get("/statistiques?debut=2027-02-01&fin=2027-02-28").json()
    assert r["totaux"]["caNet"] == "-4300.00"
