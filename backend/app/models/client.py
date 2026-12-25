from typing import Annotated

from pydantic import BaseModel, BeforeValidator, EmailStr, Field, StringConstraints

Nom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# Un champ de formulaire vide vaut « pas d'adresse »
Email = Annotated[EmailStr | None, BeforeValidator(lambda v: None if v == "" else v)]


class ClientCreation(BaseModel):
    nom: Nom
    email: Email = None


class ClientModification(BaseModel):
    # nom peut être omis, mais pas mis à null
    nom: Nom = None
    email: Email = None


class Client(BaseModel):
    id: str = Field(alias="_id")
    nom: str
    email: str | None = None
