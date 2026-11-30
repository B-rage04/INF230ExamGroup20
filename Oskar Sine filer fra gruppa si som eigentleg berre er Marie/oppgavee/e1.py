"""Group 12: Marie Kjelbergnes, Sara Haddad, Anne Aamodt, Oskar Nerheim"""
import mariadb
import sys
import pandas as pd
from datetime import datetime
from pathlib import Path
import csv

BASE_DIR = Path(__file__).resolve().parent
NULL_MARKERS = {"", "null", "NULL"}
BOOLEANS = {"true": True, "false": False}

SEPARATOR = ","
TABLES_AND_FILES = {
    "compute_node": "e1_compute_nodes.csv",
    "person": "e1_persons.csv",
    "numeric_result": "e1_numeric_results.csv",
    "simulation_model": "e1_simulation_models.csv",
    "external_dataset": "e1_external_datasets.csv",
    "simulation_run": "e1_simulation_runs.csv",
    "reproduction_assessment": "e1_reproduction_assessments.csv"
}

def convert(value):
    """CSV text -> Python value. The connector turns these into proper SQL values."""
    value = value.strip()
    if value in NULL_MARKERS:
        return None
    if value.lower() in BOOLEANS:
        return BOOLEANS[value.lower()]
    return value

def run_sql_file(cur, file_path):
    """Run a schema file statement by statement (the connector runs one statement per execute)."""
    sql = Path(file_path).read_text(encoding="utf-8")
    for statement in sql.split(";"):
        code = "\n".join(l for l in statement.splitlines()
                         if not l.strip().startswith("--")).strip()
        if code:
            cur.execute(code)

def read_csv(file_path):
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=SEPARATOR)
        columns = [c.strip() for c in next(reader)]
        rows = [tuple(convert(v) for v in row) for row in reader if row]
    for i, row in enumerate(rows, start=2):
        if len(row) != len(columns):
            raise ValueError(f"{file_path}, line {i}: expected {len(columns)} values, got {len(row)}")
    return columns, rows


def load_table(cur, table, file_path):
    columns, rows = read_csv(file_path)
    column_list = ", ".join(f"`{c}`" for c in columns)
    placeholders = ", ".join("?" for _ in columns)
    sql = f"insert into `{table}` ({column_list}) values ({placeholders})"
    cur.executemany(sql, rows)
    print(f"Inserted {len(rows)} row(s) into {table} from {file_path.name}")

def main():
    # collation: uft8mb4_uca1400_ai_ci
    try:
        conn = mariadb.connect(
            user = "root",
            password = "passord123",
            host = "127.0.0.1",
            port = 3306,
            database = "worksheet-d"
        )
    except mariadb.Error as e:
        print(f"Error connecting to MariaDB Platform: {e}")
        sys.exit(1)

    cur = conn.cursor()

    try:
        # reset the database and establish the schema from assignment D
        run_sql_file(cur, BASE_DIR / "dropitall.sql")
        run_sql_file(cur, BASE_DIR / "D2.sql")

        for table, file_name in TABLES_AND_FILES.items():
            load_table(cur, table, BASE_DIR / file_name)

        conn.commit()  # make sure that everything we did was commited for E.2
    except (mariadb.Error, ValueError, OSError) as e:
        conn.rollback()
        print(f"Ingest failed, nothing was committed: {e}")
        conn.close()
        sys.exit(1)

    for table in TABLES_AND_FILES:
        cur.execute(f"select * from `{table}`")
        columns = [col[0] for col in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=columns)
        print(f"\n=== {table} ({len(df)} rows) ===")
        print(df.to_string(index=False) if not df.empty else "(empty)")
 
    conn.close()


if __name__ == "__main__":
    main()

