from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


# Modele pour creer une categorie
class CategorieCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    nom: str = Field(min_length=2, max_length=100)

    parentId: Optional[str] = Field(
        default=None,
        min_length=1
    )


# Modele pour modifier une categorie
class CategorieUpdate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    nom: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    parentId: Optional[str] = Field(
        default=None,
        min_length=1
    )


# Modele pour retourner une categorie
class CategorieResponse(BaseModel):

    id: str
    nom: str
    parentId: Optional[str] = None