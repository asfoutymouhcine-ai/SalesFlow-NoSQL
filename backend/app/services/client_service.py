
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from pymongo.errors import PyMongoError

from app.config.mongodb import db
from app.models.client import ClientCreate, ClientUpdate


# Collections MongoDB
clients_collection = db["clients"]
ventes_collection = db["ventes"]
sync_collection = db["sync"]


def maintenant():
    """Retourne la date actuelle en UTC."""
    return datetime.now(timezone.utc)


def formater_client(document):
    """Transforme un document MongoDB en réponse API."""
    if document is None:
        return None

    return {
        "_id": str(document["_id"]),
        "nom": document["nom"],
        "email": document.get("email"),
    }


def obtenir_client(client_id, session=None):
    """Recherche un client par son identifiant."""
    client = clients_collection.find_one(
        {"_id": client_id},
        session=session
    )

    if client is None:
        raise HTTPException(
            status_code=404,
            detail="Client introuvable"
        )

    return client


def ajouter_evenement(
    client_id,
    operation,
    version,
    session
):
    """Ajoute un événement dans l'outbox sync."""
    sync_collection.insert_one(
        {
            "_id": str(uuid4()),
            "typeEntite": "client",
            "entiteId": client_id,
            "operation": operation,
            "version": version,
            "etat": "en_attente",
            "dateModification": maintenant(),
        },
        session=session
    )


def creer_client(donnees: ClientCreate):
    """Crée un client et son événement outbox."""
    client_id = str(uuid4())

    document = {
        "_id": client_id,
        "nom": donnees.nom,
        "email": donnees.email,
        "version": 1,
    }

    def transaction(session):
        clients_collection.insert_one(
            document.copy(),
            session=session
        )

        ajouter_evenement(
            client_id,
            "CREATE",
            1,
            session
        )

    with db.client.start_session() as session:
        session.with_transaction(transaction)

    return formater_client(document)


def lister_clients():
    """Retourne tous les clients."""
    documents = clients_collection.find().sort("_id", 1)
    return [formater_client(doc) for doc in documents]


def consulter_client(client_id: str):
    """Consulte un client existant."""
    return formater_client(obtenir_client(client_id))


def modifier_client(
    client_id: str,
    donnees: ClientUpdate
):
    """Modifie un client et trace la modification."""
    modifications = donnees.model_dump(
        exclude_unset=True
    )

    if not modifications:
        raise HTTPException(
            status_code=400,
            detail="Aucune modification fournie"
        )

    resultat = None

    def transaction(session):
        nonlocal resultat

        client = obtenir_client(client_id, session)
        nouvelle_version = client.get("version", 1) + 1

        clients_collection.update_one(
            {
                "_id": client_id,
                "version": client.get("version", 1)
            },
            {
                "$set": modifications,
                "$inc": {"version": 1}
            },
            session=session
        )

        ajouter_evenement(
            client_id,
            "UPDATE",
            nouvelle_version,
            session
        )

        resultat = clients_collection.find_one(
            {"_id": client_id},
            session=session
        )

    with db.client.start_session() as session:
        session.with_transaction(transaction)

    return formater_client(resultat)


def supprimer_client(client_id: str):
    """
    Supprime un client uniquement s'il
    n'est référencé par aucune vente (RG02).
    """
    def transaction(session):
        client = obtenir_client(client_id, session)

        vente_existante = ventes_collection.find_one(
            {"clientId": client_id},
            {"_id": 1},
            session=session
        )

        if vente_existante is not None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Suppression impossible : "
                    "client référencé par une vente"
                )
            )

        version = client.get("version", 1) + 1

        clients_collection.delete_one(
            {"_id": client_id},
            session=session
        )

        ajouter_evenement(
            client_id,
            "DELETE",
            version,
            session
        )

    with db.client.start_session() as session:
        session.with_transaction(transaction)

    return None
