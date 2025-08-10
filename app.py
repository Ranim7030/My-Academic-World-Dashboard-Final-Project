import os
from typing import Any, Dict, List, Tuple

import plotly.express as px
from dash import Dash, Input, Output, dcc, html, dash_table
import dash_bootstrap_components as dbc
import dash_cytoscape as cyto
from dotenv import load_dotenv

from mysql_utils import (
    get_sales_by_category,
    count_rows_in_table,
    ping_mysql,
)
from mongodb_utils import (
    count_documents,
    ping_mongo,
    search_publications,
)
from neo4j_utils import (
    fetch_person_relation_graph,
    ping_neo4j,
)


load_dotenv()

USE_DEMO_DATA: bool = os.getenv("USE_DEMO_DATA", "true").lower() in {"1", "true", "yes"}

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server


def demo_mysql_sales() -> Tuple[List[str], List[float]]:
    categories = ["A", "B", "C", "D", "E", "F"]
    totals = [1200, 950, 850, 700, 430, 250]
    return categories, totals


def demo_publications() -> List[Dict[str, Any]]:
    return [
        {"title": "Deep Learning for NLP", "authors": "Smith, J.; Doe, A.", "year": 2021, "journal": "AI Journal"},
        {"title": "Graph Databases in Practice", "authors": "Lee, K.", "year": 2020, "journal": "Data Systems"},
        {"title": "Scalable ETL on Cloud", "authors": "Patel, R.; Kim, S.", "year": 2019, "journal": "CloudEng"},
    ]


def demo_neo4j_elements() -> List[Dict[str, Any]]:
    nodes = [
        {"data": {"id": "Alice", "label": "Alice"}},
        {"data": {"id": "Bob", "label": "Bob"}},
        {"data": {"id": "Carol", "label": "Carol"}},
        {"data": {"id": "Dave", "label": "Dave"}},
    ]
    edges = [
        {"data": {"source": "Alice", "target": "Bob", "label": "KNOWS"}},
        {"data": {"source": "Bob", "target": "Carol", "label": "WORKS_WITH"}},
        {"data": {"source": "Alice", "target": "Dave", "label": "FRIENDS"}},
    ]
    return nodes + edges


# Layout
app.layout = dbc.Container(
    [
        dbc.Row(
            [
                dbc.Col(html.H2("Multi-DB Data Dashboard"), md=8),
                dbc.Col(
                    dbc.ButtonGroup(
                        [
                            dbc.Badge("MySQL", id="badge-mysql", color="secondary", className="me-1"),
                            dbc.Badge("MongoDB", id="badge-mongo", color="secondary", className="me-1"),
                            dbc.Badge("Neo4j", id="badge-neo4j", color="secondary"),
                        ]
                    ),
                    md=4,
                    className="text-end",
                ),
            ],
            align="center",
            className="my-3",
        ),
        dbc.Row(
            [
                dbc.Alert(
                    "Set your database credentials in .env or environment variables. "
                    "Toggle USE_DEMO_DATA=false to fetch live data.",
                    color="info",
                    dismissable=True,
                )
            ]
        ),
        # KPI widgets (3)
        dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardHeader("MySQL Rows (sales)"), dbc.CardBody(html.H4(id="kpi-mysql", className="card-title"))]), md=4),
                dbc.Col(dbc.Card([dbc.CardHeader("MongoDB Docs (orders)"), dbc.CardBody(html.H4(id="kpi-mongo", className="card-title"))]), md=4),
                dbc.Col(dbc.Card([dbc.CardHeader("Neo4j Nodes (Person)"), dbc.CardBody(html.H4(id="kpi-neo4j", className="card-title"))]), md=4),
            ],
            className="mb-4",
        ),
        # Charts/Search/Graph widgets (3)
        dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardHeader("Top Categories (MySQL)"), dbc.CardBody(dcc.Graph(id="chart-mysql"))]), md=4),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader("Search Publications (MongoDB)"),
                            dbc.CardBody(
                                [
                                    dcc.Input(
                                        id="pub-search",
                                        placeholder="Enter keyword (e.g., graph, learning, cloud)...",
                                        type="text",
                                        debounce=True,
                                        style={"width": "100%", "marginBottom": "0.5rem"},
                                    ),
                                    dash_table.DataTable(
                                        id="pub-results",
                                        columns=[
                                            {"name": "Title", "id": "title"},
                                            {"name": "Authors", "id": "authors"},
                                            {"name": "Year", "id": "year"},
                                            {"name": "Journal", "id": "journal"},
                                        ],
                                        data=[],
                                        page_size=6,
                                        style_table={"height": "360px", "overflowY": "auto"},
                                        style_cell={"textAlign": "left", "fontSize": 12},
                                    ),
                                ]
                            ),
                        ]
                    ),
                    md=4,
                ),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader("Person Relationship Graph (Neo4j)"),
                            dbc.CardBody(
                                cyto.Cytoscape(
                                    id="graph-neo4j",
                                    layout={"name": "cose"},
                                    style={"width": "100%", "height": "420px", "border": "1px solid #eee"},
                                    elements=[],
                                    stylesheet=[
                                        {"selector": "node", "style": {"label": "data(label)", "font-size": 10}},
                                        {
                                            "selector": "edge",
                                            "style": {"curve-style": "bezier", "target-arrow-shape": "triangle", "label": "data(label)", "font-size": 8},
                                        },
                                    ],
                                )
                            ),
                        ]
                    ),
                    md=4,
                ),
            ]
        ),
        dcc.Interval(id="refresh-interval", interval=30_000, n_intervals=0),
    ],
    fluid=True,
)


# Callbacks
@app.callback(
    Output("badge-mysql", "color"),
    Output("badge-mongo", "color"),
    Output("badge-neo4j", "color"),
    Input("refresh-interval", "n_intervals"),
)
def update_badges(_):
    try:
        mysql_ok = ping_mysql()
    except Exception:
        mysql_ok = False
    try:
        mongo_ok = ping_mongo()
    except Exception:
        mongo_ok = False
    try:
        neo4j_ok = ping_neo4j()
    except Exception:
        neo4j_ok = False

    return (
        ("success" if mysql_ok else "secondary"),
        ("success" if mongo_ok else "secondary"),
        ("success" if neo4j_ok else "secondary"),
    )


@app.callback(
    Output("kpi-mysql", "children"),
    Output("kpi-mongo", "children"),
    Output("kpi-neo4j", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_kpis(_):
    # MySQL KPI
    mysql_value: str
    if not USE_DEMO_DATA:
        try:
            mysql_count = count_rows_in_table("sales")
            mysql_value = f"{mysql_count:,}"
        except Exception:
            mysql_value = "Demo"
    else:
        mysql_value = "Demo"

    # Mongo KPI
    mongo_value: str
    if not USE_DEMO_DATA:
        try:
            mongo_count = count_documents("orders")
            mongo_value = f"{mongo_count:,}"
        except Exception:
            mongo_value = "Demo"
    else:
        mongo_value = "Demo"

    # Neo4j KPI
    neo4j_value: str
    if not USE_DEMO_DATA:
        try:
            # Count Person nodes
            from neo4j_utils import run_cypher

            row = run_cypher("MATCH (n:Person) RETURN count(n) AS cnt")[0]
            neo4j_value = f"{int(row['cnt']):,}"
        except Exception:
            neo4j_value = "Demo"
    else:
        neo4j_value = "Demo"

    return mysql_value, mongo_value, neo4j_value


@app.callback(
    Output("chart-mysql", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def update_mysql_chart(_):
    try:
        if not USE_DEMO_DATA:
            rows = get_sales_by_category(limit=10)
            if rows and all(k in rows[0] for k in ("category", "total_amount")):
                categories = [r.get("category", "") for r in rows]
                totals = [r.get("total_amount", 0) for r in rows]
            else:
                categories, totals = demo_mysql_sales()
        else:
            categories, totals = demo_mysql_sales()
    except Exception:
        categories, totals = demo_mysql_sales()

    fig = px.bar(x=categories, y=totals, labels={"x": "category", "y": "total_amount"}, title="Top Categories by Sales Amount")
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=420)
    return fig


@app.callback(
    Output("pub-results", "data"),
    Input("pub-search", "value"),
)
def update_publication_results(keyword):
    if not keyword or not keyword.strip():
        return demo_publications() if USE_DEMO_DATA else []

    try:
        if USE_DEMO_DATA:
            # Simple demo matching
            kw = keyword.lower()
            return [
                p for p in demo_publications()
                if kw in p["title"].lower() or kw in str(p.get("authors", "")).lower() or kw in str(p.get("journal", "")).lower()
            ]
        else:
            results = search_publications(keyword=keyword, collection_name=os.getenv("PUBLICATIONS_COLLECTION", "publications"), limit=20)
            # Normalize authors field to string if it's a list
            for r in results:
                authors = r.get("authors")
                if isinstance(authors, list):
                    r["authors"] = ", ".join(map(str, authors))
            return results
    except Exception:
        return demo_publications()


@app.callback(
    Output("graph-neo4j", "elements"),
    Input("refresh-interval", "n_intervals"),
)
def update_neo4j_graph(_):
    try:
        if not USE_DEMO_DATA:
            elements = fetch_person_relation_graph(limit=30)
            if not elements:
                elements = demo_neo4j_elements()
        else:
            elements = demo_neo4j_elements()
    except Exception:
        elements = demo_neo4j_elements()

    return elements


if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=int(os.getenv("PORT", "8050")), debug=True)