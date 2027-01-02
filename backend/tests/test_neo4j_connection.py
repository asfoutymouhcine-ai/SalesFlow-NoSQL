from app.config.neo4j import neo4j_session


def test_neo4j_connection():
    with neo4j_session() as session:
        record = session.run("RETURN 1 AS result").single(strict=True)
        assert record["result"] == 1
