import os
from typing import Any, Dict, List, Optional, Tuple

import mysql.connector
from mysql.connector import MySQLConnection


def get_mysql_connection() -> MySQLConnection:
    """Create and return a new MySQL connection using environment variables.

    Required environment variables:
    - MYSQL_HOST
    - MYSQL_PORT (optional; defaults to 3306)
    - MYSQL_USER
    - MYSQL_PASSWORD
    - MYSQL_DB

    To connect your database, set these variables in your environment or a .env file.
    """
    host = os.getenv("MYSQL_HOST")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    database = os.getenv("MYSQL_DB")

    if not all([host, user, password, database]):
        raise ValueError(
            "Missing MySQL environment variables. Please set MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB."
        )

    connection: MySQLConnection = mysql.connector.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        connection_timeout=5,
        autocommit=True,
    )
    return connection


def ping_mysql() -> bool:
    """Return True if a connection to MySQL can be established and pinged."""
    try:
        connection = get_mysql_connection()
        try:
            connection.ping(reconnect=False, attempts=1, delay=0)
            return True
        finally:
            connection.close()
    except Exception:
        return False


def execute_mysql_query(query: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
    """Execute a SELECT query and return rows as a list of dictionaries."""
    connection = get_mysql_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params or ())
        rows: List[Dict[str, Any]] = cursor.fetchall()
        return rows
    finally:
        try:
            cursor.close()
        except Exception:
            pass
        connection.close()


def count_rows_in_table(table_name: str) -> int:
    """Return the total row count for a given table name.

    The table name is validated to allow only alphanumeric and underscore characters.
    """
    import re

    if not re.fullmatch(r"[A-Za-z0-9_]+", table_name):
        raise ValueError("Invalid table name. Only alphanumeric and underscore are allowed.")

    rows = execute_mysql_query(f"SELECT COUNT(*) AS total_count FROM {table_name}")
    return int(rows[0]["total_count"]) if rows else 0


def get_sales_by_category(limit: int = 10) -> List[Dict[str, Any]]:
    """Example aggregation from a hypothetical 'sales' table.

    Expects columns: category VARCHAR, amount DECIMAL/NUMERIC.
    """
    query = (
        "SELECT category, SUM(amount) AS total_amount "
        "FROM sales GROUP BY category ORDER BY total_amount DESC LIMIT %s"
    )
    return execute_mysql_query(query, (limit,))