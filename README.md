## Multi-DB Data Dashboard (Dash)

This project is a Dash dashboard that connects to three databases: MySQL, MongoDB, and Neo4j. It ships with demo data enabled by default so you can run it immediately and then switch to live databases when you're ready.

### Features (6 widgets)
- MySQL KPI: total rows in `sales` table
- MongoDB KPI: total documents in `orders` collection
- Neo4j KPI: total `Person` nodes
- Bar chart: MySQL `sales` aggregated by `category`
- Pie chart: MongoDB `orders` aggregated by `status`
- Network graph: Neo4j `Person` relationships

### 1) Setup

1. Create and activate a Python 3.10+ virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy the example env and edit credentials:
   ```bash
   cp .env.example .env
   ```

### 2) Configure database connections
Set the following environment variables (e.g., in `.env`):

- MySQL
  - `MYSQL_HOST`
  - `MYSQL_PORT` (optional; defaults to 3306)
  - `MYSQL_USER`
  - `MYSQL_PASSWORD`
  - `MYSQL_DB`
- MongoDB
  - `MONGO_URI` (e.g., `mongodb://localhost:27017`)
  - `MONGO_DB`
- Neo4j
  - `NEO4J_URI` (e.g., `neo4j://localhost:7687`)
  - `NEO4J_USER`
  - `NEO4J_PASSWORD`

By default the app uses demo data: `USE_DEMO_DATA=true`. Once your databases are ready, set `USE_DEMO_DATA=false` to fetch live data.

Expected example data when using live connections (you can adapt queries to your schema):
- MySQL: table `sales(category VARCHAR, amount DECIMAL, ...)`
- MongoDB: collection `orders` with `status` field
- Neo4j: nodes labeled `Person` with relationships between them

### 3) Run the app
```bash
python app.py
```
The app will start on `http://localhost:8050/`.

### 4) File structure
- `app.py`: Dash app and callbacks
- `mysql_utils.py`: MySQL connection helpers and queries
- `mongodb_utils.py`: MongoDB connection helpers and aggregations
- `neo4j_utils.py`: Neo4j connection helpers and graph fetch

### Notes
- The badges at the top turn green when a database connection is successful.
- If a connection or query fails, the app falls back to demo data so the UI remains responsive.
- Customize queries in `*_utils.py` files to match your schema.