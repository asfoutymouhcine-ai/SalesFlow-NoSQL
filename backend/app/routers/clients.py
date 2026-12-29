import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response

from app.config.database import get_db, run_transaction
from app.models.client import Client, ClientCreation, ClientModification
from app.services.sync import mettre_en_file

router = APIRouter(prefix="/clients", tags=["clients"])


def trouver(db, client_id, session=None):
    client = db.clients.find_one({"_id": client_id}, session=session)
    if client is None:
        raise HTTPException(404, "Client introuvable")
    return client


@router.get("", response_model=list[Client])
def lister(q: str = "", db=Depends(get_db)):
    filtre = {"nom": {"$regex": re.escape(q.strip()), "$options": "i"}} if q.strip() else {}
    return list(db.clients.find(filtre).sort("nom", 1))


@router.post("", response_model=Client, status_code=201)
def creer(donnees: ClientCreation, db=Depends(get_db)):
    client = {"_id": uuid4().hex, **donnees.model_dump()}

    def operation(session):
        db.clients.insert_one(client, session=session)
        mettre_en_file(db, "client", client["_id"], "CREATE", session)

    run_transaction(db, operation)
    return client


@router.get("/{client_id}", response_model=Client)
def consulter(client_id: str, db=Depends(get_db)):
    return trouver(db, client_id)


@router.patch("/{client_id}", response_model=Client)
def modifier(client_id: str, donnees: ClientModification, db=Depends(get_db)):
    changements = donnees.model_dump(exclude_unset=True)

    def operation(session):
        trouver(db, client_id, session)
        if changements:
            db.clients.update_one({"_id": client_id}, {"$set": changements}, session=session)
            mettre_en_file(db, "client", client_id, "UPDATE", session)
        return trouver(db, client_id, session)

    return run_transaction(db, operation)


@router.delete("/{client_id}", status_code=204)
def supprimer(client_id: str, db=Depends(get_db)):
    def operation(session):
        trouver(db, client_id, session)
        # RG02 : toute vente bloque, même annulée
        if db.ventes.find_one({"clientId": client_id}, session=session):
            raise HTTPException(409, "Suppression impossible : une vente référence ce client")
        db.clients.delete_one({"_id": client_id}, session=session)
        mettre_en_file(db, "client", client_id, "DELETE", session)

    run_transaction(db, operation)
    return Response(status_code=204)
