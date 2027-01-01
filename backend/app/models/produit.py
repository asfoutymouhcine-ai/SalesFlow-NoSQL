
from decimal import Decimal, InvalidOperation
from typing import Annotated
from uuid import uuid4

from bson.decimal128 import Decimal128
from pydantic import BaseModel, Field, field_validator


# Validation du prix sous forme de chaîne décimale.
# Exemple : "1499.90"
class ProduitBase(BaseModel):
    nom: str = Field(min_length=1)
    prix: str
    stock: int = Field(ge=0, strict=True)
    categorieId: str = Field(min_length=1)

    @field_validator("nom", "categorieId")
    @classmethod
    def valider_texte(cls, valeur: str) -> str:
        valeur = valeur.strip()
        if not valeur:
            raise ValueError("Ce champ est obligatoire")
        return valeur

    @field_validator("prix")
    @classmethod
    def valider_prix(cls, valeur: str) -> str:
        try:
            prix = Decimal(valeur)
        except (InvalidOperation, ValueError):
            raise ValueError("Prix décimal invalide")

        if not prix.is_finite() or prix < 0:
            raise ValueError("Le prix doit être positif ou nul")

        if prix.as_tuple().exponent < -2:
            raise ValueError("Maximum deux chiffres après la virgule")

        if len(prix.as_tuple().digits) > 34:
            raise ValueError("Prix trop grand pour Decimal128")

        return format(prix, "f")


# Données nécessaires à la création.
class ProduitCreate(ProduitBase):
    pass


# Modification partielle du produit.
class ProduitUpdate(BaseModel):
    nom: str | None = None
    prix: str | None = None
    stock: int | None = Field(default=None, ge=0, strict=True)
    categorieId: str | None = None

    @field_validator("nom", "categorieId")
    @classmethod
    def valider_texte(cls, valeur: str | None) -> str | None:
        if valeur is None:
            return None
        valeur = valeur.strip()
        if not valeur:
            raise ValueError("Ce champ ne peut pas être vide")
        return valeur

    @field_validator("prix")
    @classmethod
    def valider_prix(cls, valeur: str | None) -> str | None:
        if valeur is None:
            return None
        return ProduitBase.valider_prix(valeur)


# Structure retournée par l'API.
class ProduitResponse(ProduitBase):
    id: str = Field(alias="_id")

    model_config = {"populate_by_name": True}


# Conversion API -> MongoDB.
def produit_vers_mongo(produit: ProduitCreate) -> dict:
    donnees = produit.model_dump()
    donnees["_id"] = str(uuid4())
    donnees["prix"] = Decimal128(donnees["prix"])
    return donnees


# Conversion MongoDB -> API.
def produit_depuis_mongo(document: dict) -> dict:
    resultat = document.copy()
    resultat["prix"] = str(document["prix"].to_decimal())
    return resultat
