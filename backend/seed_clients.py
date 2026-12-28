"""Crée les fiches Sara et Amine. Peut être relancé sans doublon."""
from app.config.database import get_db, run_transaction
from app.services.sync import mettre_en_file

CLIENTS = [
    {"_id": "C001", "nom": "Sara", "email": None},
    {"_id": "C002", "nom": "Amine", "email": None},
]


def inserer(db):
    for client in CLIENTS:
        def operation(session, client=client):
            if db.clients.find_one({"_id": client["_id"]}, session=session):
                return
            db.clients.insert_one(dict(client), session=session)
            mettre_en_file(db, "client", client["_id"], "CREATE", session)

        run_transaction(db, operation)


if __name__ == "__main__":
    inserer(get_db())
    print("Sara (C001) et Amine (C002) prêts.")
