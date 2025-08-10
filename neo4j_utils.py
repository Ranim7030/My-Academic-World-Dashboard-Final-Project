import os
from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase, Driver


def get_neo4j_driver() -> Driver:
    """Create and return a new Neo4j driver using environment variables.

    Required environment variables:
    - NEO4J_URI (e.g., bolt://localhost:7687 or neo4j://localhost:7687)
    - NEO4J_USER
    - NEO4J_PASSWORD

    To connect your database, set these variables in your environment or a .env file.
    """
    uri = os.getenv("NEO4J_URI")
    user = os.getenv("NEO4J_USER")
    password = os.getenv("NEO4J_PASSWORD")

    if not all([uri, user, password]):
        raise ValueError("Missing Neo4j environment variables. Please set NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD.")

    driver: Driver = GraphDatabase.driver(uri, auth=(user, password))
    return driver


def ping_neo4j() -> bool:
    try:
        driver = get_neo4j_driver()
        try:
            with driver.session() as session:
                _ = session.run("RETURN 1 AS ok").single()
            return True
        finally:
            driver.close()
    except Exception:
        return False


def run_cypher(query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    driver = get_neo4j_driver()
    try:
        with driver.session() as session:
            result = session.run(query, params or {})
            rows = [record.data() for record in result]
            return rows
    finally:
        driver.close()


def fetch_person_relation_graph(limit: int = 30) -> List[Dict[str, Any]]:
    """Fetch a small graph of people and their relationships for visualization.

    Expects nodes with label Person and relationships of any type between them.
    Returns Cytoscape element dicts: [{ 'data': {...} }, ...]
    """
    cypher = (
        "MATCH (p:Person)-[r]->(q:Person) "
        "RETURN p.name AS source, q.name AS target, TYPE(r) AS rel LIMIT $limit"
    )
    rows = run_cypher(cypher, {"limit": limit})

    # Build unique nodes and edges for Cytoscape
    nodes_seen = set()
    elements: List[Dict[str, Any]] = []

    for row in rows:
        src = row.get("source")
        tgt = row.get("target")
        rel = row.get("rel")
        if src and src not in nodes_seen:
            elements.append({"data": {"id": src, "label": src}})
            nodes_seen.add(src)
        if tgt and tgt not in nodes_seen:
            elements.append({"data": {"id": tgt, "label": tgt}})
            nodes_seen.add(tgt)
        if src and tgt:
            elements.append({"data": {"source": src, "target": tgt, "label": rel or "REL"}})

    return elements