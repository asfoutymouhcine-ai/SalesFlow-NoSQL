
"""
Modeles Pydantic du module Ventes.

SalesFlow-NoSQL
Validation des donnees recues par FastAPI.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# ============================================
# STATUTS D'UNE VENTE
# ============================================

class StatutVente(str, Enum):
    EN_ATTENTE = "en_attente"
    CONFIRMEE = "confirmee"
    PAYEE = "payee"
    ANNULEE = "annulee"
    REMBOURSEE = "remboursee"


# ============================================
# LIGNE D'UNE VENTE
# ============================================

# Données envoyées par le client lors de la création.
# Le prix n'est jamais fourni par le client.
class LigneVenteCreate(BaseModel):
    produitId: str = Field(min_length=1)
    quantite: int = Field(gt=0)


# Données retournées par l'API et stockées dans MongoDB.
# Le prix est récupéré depuis la collection produits.
class LigneVenteResponse(LigneVenteCreate):
    prixUnitaire: Decimal = Field(ge=0)


# ============================================
# CREATION D'UNE VENTE
# ============================================

class VenteCreate(BaseModel):
    """
    Donnees fournies par le client.

    Le montant, la date et le statut
    seront calcules par le backend.
    """

    clientId: str = Field(min_length=1)

    lignes: list[LigneVenteCreate] = Field(
        min_length=1
    )


# ============================================
# MODIFICATION D'UNE VENTE
# ============================================

class VenteUpdate(BaseModel):
    """
    Modifications autorisees uniquement
    pour une vente en attente.
    """

    clientId: Optional[str] = Field(
        default=None,
        min_length=1
    )

    lignes: Optional[list[LigneVenteCreate]] = Field(
        default=None,
        min_length=1
    )


# ============================================
# REPONSE DE L'API
# ============================================

class VenteResponse(BaseModel):
    """
    Representation complete d'une vente.

    Les dates facultatives restent nulles
    tant que l'operation correspondante
    n'a pas eu lieu.
    """

    model_config = ConfigDict(
        populate_by_name=True
    )

    id: str = Field(alias="_id")

    clientId: str

    date: datetime

    statut: StatutVente

    montant: Decimal = Field(ge=0)

    datePaiement: Optional[datetime] = None

    dateRemboursement: Optional[datetime] = None

    montantRembourse: Decimal = Field(
        default=Decimal("0.00"),
        ge=0
    )

    retourEnStock: bool = False

    lignes: list[LigneVenteResponse] = Field(
        min_length=1
    )
