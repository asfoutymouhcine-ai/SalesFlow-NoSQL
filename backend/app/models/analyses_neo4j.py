from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator


def en_dirhams(centimes):
    # Éviter les arrondis des nombres flottants lors du passage à l'API.
    return format(Decimal(centimes) / 100, ".2f")


Montant = Annotated[str, BeforeValidator(en_dirhams)]
DateVente = Annotated[str, BeforeValidator(str)]


class Recommandation(BaseModel):
    produitId: str
    nom: str
    score: int


class Association(BaseModel):
    produitA: str
    produitB: str
    nbClients: int


class ClientSimilaire(BaseModel):
    clientId: str
    nom: str
    nbProduitsCommuns: int
    produitsCommuns: list[str]


class Option(BaseModel):
    id: str
    nom: str | None = None


class Categorie(Option):
    parentId: str | None


class Options(BaseModel):
    clients: list[Option]
    produits: list[Option]
    categories: list[Categorie]


class AchatCategorie(BaseModel):
    categorieId: str
    categorie: str
    sousCategorieId: str | None
    sousCategorie: str | None
    quantiteTotale: int


class Ligne(BaseModel):
    produitId: str
    quantite: int
    prixUnitaire: Montant


class Vente(BaseModel):
    id: str
    date: DateVente
    statut: str
    montant: Montant
    datePaiement: DateVente | None = None
    dateRemboursement: DateVente | None = None
    montantRembourse: Montant | None = None
    retourEnStock: bool | None = None
    lignes: list[Ligne]


class AnalyseClient(BaseModel):
    clientsSimilaires: list[ClientSimilaire]
    categories: list[AchatCategorie]
    historique: list[Vente]
