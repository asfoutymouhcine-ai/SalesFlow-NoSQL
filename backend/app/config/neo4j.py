import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, DriverError, Neo4jError

load_dotenv(Path(__file__).resolve().parents[3] / ".env")


@contextmanager
def neo4j_session():
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "")
    database = os.getenv("NEO4J_DATABASE", "neo4j")

    try:
        with GraphDatabase.driver(uri, auth=(user, password)) as driver:
            driver.verify_connectivity()
            with driver.session(database=database) as session:
                yield session
    except AuthError as exc:
        raise ConnectionError("Vérifier NEO4J_USER et NEO4J_PASSWORD dans .env.") from exc
    except DriverError as exc:
        raise ConnectionError("Vérifier l’instance Neo4j et NEO4J_URI.") from exc
    except Neo4jError as exc:
        raise RuntimeError(f"Erreur Neo4j sur la base {database} ({exc.code}).") from exc
