from pathlib import Path
import duckdb, pyarrow.parquet as pq
p=Path(__file__).resolve().parents[1]/"data"
print(pq.read_table(p/"products.parquet").to_pylist())
print(duckdb.connect(str(p/"shop.duckdb"),read_only=True).execute("SELECT * FROM products").fetchall())
