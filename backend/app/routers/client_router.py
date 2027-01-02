
from fastapi import APIRouter, status

from app.models.client import (
    ClientCreate,
    ClientUpdate,
    ClientResponse,
)

from app.services.client_service import (
    creer_client,
    lister_clients,
    consulter_client,
    modifier_client,
    supprimer_client,
)


# Toutes les routes commencent par /clients
router = APIRouter(
    prefix="/clients",
    tags=["Clients"],
)


# POST /clients : créer un nouveau client
@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
)
def creer(donnees: ClientCreate):
    return creer_client(donnees)


# GET /clients : récupérer tous les clients
@router.get(
    "",
    response_model=list[ClientResponse],
)
def lister():
    return lister_clients()


# GET /clients/{client_id} : consulter un client
@router.get(
    "/{client_id}",
    response_model=ClientResponse,
)
def consulter(client_id: str):
    return consulter_client(client_id)


# PATCH /clients/{client_id} : modifier un client
@router.patch(
    "/{client_id}",
    response_model=ClientResponse,
)
def modifier(client_id: str, donnees: ClientUpdate):
    return modifier_client(client_id, donnees)


# DELETE /clients/{client_id} : supprimer un client
@router.delete(
    "/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def supprimer(client_id: str):
    supprimer_client(client_id)
    return None
