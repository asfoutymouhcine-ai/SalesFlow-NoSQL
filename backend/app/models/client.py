
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# Données envoyées pour créer un client
class ClientCreate(BaseModel):
    nom: str = Field(min_length=1)
    email: Optional[str] = None


# Données autorisées pour modifier un client
class ClientUpdate(BaseModel):
    nom: Optional[str] = Field(default=None, min_length=1)
    email: Optional[str] = None


# Données renvoyées par l'API
class ClientResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    nom: str
    email: Optional[str] = None

