import logging
from google.cloud import bigquery

PROJECT_ID = "your_project_id"
SOURCE_TABLE = "your_project_id.source_dataset.your_table"
TARGET_TABLE = "your_project_id.target_dataset.your_table"
JOIN_KEY = "your_primary_key"
EXCLUDE_COLUMNS = {"id", "pkid", "created_at", "updated_at"}
TOLERANCE = 0

NUMERIC_TYPES = {"INTEGER", "INT64", "FLOAT", "FLOAT64", "NUMERIC"}

logging.basicConfig(level=logging.INFO)

client = bigquery.Client(project=PROJECT_ID)

def get_numeric_columns(table):
    table_obj = client.get_table(table)
    return [
        f.name for f in table_obj.schema
        if f.field_type in NUMERIC_TYPES and f.name not in EXCLUDE_COLUMNS
    ]

def get_common_columns(src, tgt):
    return list(set(get_numeric_columns(src)).intersection(get_numeric_columns(tgt)))

def row_count(table):
    q = f"SELECT COUNT(*) as cnt FROM `{table}`"
    return list(client.query(q))[0].cnt

def build_query(src, tgt, columns):
    expressions = []
    for col in columns:
        expr = f"AVG(CASE WHEN s.{col} = t.{col} THEN 1 ELSE 0 END) AS {col}"
        expressions.append(expr)

    return f"""
    SELECT {",".join(expressions)}
    FROM `{src}` s
    JOIN `{tgt}` t
    ON s.{JOIN_KEY} = t.{JOIN_KEY}
    """

def run():
    print("Running audit...")

    src_count = row_count(SOURCE_TABLE)
    tgt_count = row_count(TARGET_TABLE)
    print(f"Row Count → Source: {src_count}, Target: {tgt_count}")

    columns = get_common_columns(SOURCE_TABLE, TARGET_TABLE)

    query = build_query(SOURCE_TABLE, TARGET_TABLE, columns)
    df = client.query(query).to_dataframe()

    results = df.iloc[0].to_dict()

    for col, val in results.items():
        print(f"{col}: {val:.4f}")

if __name__ == "__main__":
    run()