from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from neo4j.exceptions import Neo4jError

from app.config.neo4j import neo4j_session
from app.models.analyses_neo4j import AnalyseClient, Association, Options, Recommandation
from app.services import analyses_neo4j as cypher

router = APIRouter(tags=["Analyses Neo4j"], responses={
    404: {"description": "Identifiant inconnu"},
    422: {"description": "Paramètres invalides"},
    503: {"description": "Neo4j indisponible"},
})
ClientId = Annotated[str, Path(pattern=r"^\S+$")]
Filtre = Annotated[str | None, Query(pattern=r"^\S+$")]


def transaction():
    # Une seule transaction de lecture pour toutes les analyses d'une requête.
    try:
        with neo4j_session() as session, session.begin_transaction() as tx:
            yield tx
    except (ConnectionError, RuntimeError) as exc:
        if isinstance(exc, RuntimeError) and not isinstance(exc.__cause__, Neo4jError):
            raise
        raise HTTPException(503, "Neo4j temporairement indisponible") from exc


def filtres(categorieId: Filtre = None, sousCategorieId: Filtre = None):
    return dict(categorieId=categorieId, sousCategorieId=sousCategorieId)


def analyses(tx, classement, client_id=None):
    # FastAPI valide la syntaxe des identifiants avant la recherche en base.
    params = dict(classement, clientId=client_id, minClients=1)

    def executer(requete):
        if any(classement.values()):
            requete = cypher.avec_classement(requete)
        return [dict(row) for row in tx.run(requete, params)]

    controle = executer(cypher.VERIFIER_IDS)[0]
    if not controle["connus"]:
        raise HTTPException(404, "Client ou catégorie inconnu")
    if not controle["coherent"]:
        raise HTTPException(422, "Niveaux de catégorie incompatibles")
    return executer


@router.get("/recommandations/{clientId}", response_model=list[Recommandation])
def recommandations(clientId: ClientId, classement=Depends(filtres), tx=Depends(transaction)):
    """Filtrer les suggestions sans limiter les achats communs utilisés pour le score."""
    lire = analyses(tx, classement, clientId)
    return lire(cypher.RECOMMANDATIONS)


@router.get("/analyses/options", response_model=Options)
def options(tx=Depends(transaction)):
    """Listes du tableau de bord issues du graphe synchronisé."""
    return dict(tx.run(cypher.OPTIONS).single(strict=True))


@router.get("/analyses/associations", response_model=list[Association])
def associations(classement=Depends(filtres), tx=Depends(transaction)):
    """Les deux produits doivent correspondre au classement choisi."""
    lire = analyses(tx, classement)
    return lire(cypher.PAIRES_PRODUITS)


@router.get("/analyses/clients/{clientId}", response_model=AnalyseClient)
def analyse_client(clientId: ClientId, classement=Depends(filtres), tx=Depends(transaction)):
    """Compter les produits communs filtrés et garder chaque vente correspondante entière."""
    executer = analyses(tx, classement, clientId)
    return {
        "clientsSimilaires": executer(cypher.CLIENTS_SIMILAIRES),
        "categories": executer(cypher.CATEGORIES),
        "historique": [r["vente"] for r in executer(cypher.HISTORIQUE)],
    }
