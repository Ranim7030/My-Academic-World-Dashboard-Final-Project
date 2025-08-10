import os
from typing import Any, Dict, List, Tuple

import plotly.express as px
from dash import Dash, Input, Output, dcc, html
import dash_bootstrap_components as dbc
import dash_cytoscape as cyto
from dotenv import load_dotenv

from mysql_utils import (
    get_sales_by_category,
    count_rows_in_table,
    ping_mysql,
)
from mongodb_utils import (
    top_status_breakdown,
    count_documents,
    ping_mongo,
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


def demo_mongo_status() -> Tuple[List[str], List[int]]:
    statuses = ["Shipped", "Processing", "Cancelled", "Returned"]
    counts = [420, 260, 70, 35]
    return statuses, counts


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
        # Charts/Graph widgets (3)
        dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardHeader("Top Categories (MySQL)"), dbc.CardBody(dcc.Graph(id="chart-mysql"))]), md=4),
                dbc.Col(dbc.Card([dbc.CardHeader("Order Status Breakdown (MongoDB)"), dbc.CardBody(dcc.Graph(id="chart-mongo"))]), md=4),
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
    Output("chart-mongo", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def update_mongo_chart(_):
    try:
        if not USE_DEMO_DATA:
            rows = top_status_breakdown("orders", limit=10)
            if rows and all(k in rows[0] for k in ("_id", "count")):
                statuses = [r.get("_id", "") for r in rows]
                counts = [r.get("count", 0) for r in rows]
            else:
                statuses, counts = demo_mongo_status()
        else:
            statuses, counts = demo_mongo_status()
    except Exception:
        statuses, counts = demo_mongo_status()

    fig = px.pie(names=statuses, values=counts, title="Order Status Breakdown")
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=420)
    return fig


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