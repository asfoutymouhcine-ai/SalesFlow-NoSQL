
"""
Routes REST du module Ventes.
SalesFlow-NoSQL
"""

from fastapi import APIRouter, Query, Response, status
from pydantic import BaseModel

from app.models.vente import (
    VenteCreate,
    VenteUpdate,
    VenteResponse,
    StatutVente,
)

from app.services.vente_service import (
    creer_vente,
    lister_ventes,
    consulter_vente,
    modifier_vente,
    supprimer_vente,
    confirmer_vente,
    payer_vente,
    annuler_vente,
    rembourser_vente,
)


router = APIRouter(
    prefix="/ventes",
    tags=["Ventes"],
)


# Donnees requises pour le remboursement.
class RemboursementRequest(BaseModel):
    retourEnStock: bool = False


# RG05-RG06 : creation d'une vente
@router.post(
    "",
    response_model=VenteResponse,
    status_code=status.HTTP_201_CREATED,
)
def ajouter_vente(donnees: VenteCreate):
    return creer_vente(donnees)


# Consultation et filtres
@router.get(
    "",
    response_model=list[VenteResponse],
)
def afficher_ventes(
    statut: StatutVente | None = Query(default=None),
    clientId: str | None = Query(default=None),
):
    return lister_ventes(
        statut=statut.value if statut else None,
        client_id=clientId,
    )


# Consultation d'une vente
@router.get(
    "/{vente_id}",
    response_model=VenteResponse,
)
def rechercher_vente(vente_id: str):
    return consulter_vente(vente_id)


# RG07 : modification en attente
@router.patch(
    "/{vente_id}",
    response_model=VenteResponse,
)
def mettre_a_jour_vente(
    vente_id: str,
    donnees: VenteUpdate,
):
    return modifier_vente(vente_id, donnees)


# RG07 : suppression en attente
@router.delete(
    "/{vente_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def effacer_vente(vente_id: str):
    supprimer_vente(vente_id)
    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )


# RG08-RG09 : confirmation et debit du stock
@router.patch(
    "/{vente_id}/confirmer",
    response_model=VenteResponse,
)
def confirmer(vente_id: str):
    return confirmer_vente(vente_id)


# RG10 : paiement
@router.patch(
    "/{vente_id}/payer",
    response_model=VenteResponse,
)
def payer(vente_id: str):
    return payer_vente(vente_id)


# RG11 : annulation
@router.patch(
    "/{vente_id}/annuler",
    response_model=VenteResponse,
)
def annuler(vente_id: str):
    return annuler_vente(vente_id)


# RG12 : remboursement
@router.patch(
    "/{vente_id}/rembourser",
    response_model=VenteResponse,
)
def rembourser(
    vente_id: str,
    donnees: RemboursementRequest,
):
    return rembourser_vente(
        vente_id,
        retour_en_stock=donnees.retourEnStock,
    )
