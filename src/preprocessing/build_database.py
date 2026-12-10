import sqlite3
import pandas as pd
from src.config import PROCESSED_DIR, DB_PATH


def build_sqlite_db() -> dict[str, int]:
    if DB_PATH.exists():
        DB_PATH.unlink()

    tables = {
        "usda_foods": PROCESSED_DIR / "usda_foods.parquet",
        "daily_foods": PROCESSED_DIR / "daily_foods.parquet",
        "turkish_recipes": PROCESSED_DIR / "turkish_recipes.parquet",
        "drug_food_interactions": PROCESSED_DIR / "drug_food_interactions.parquet",
        "clinical_patients": PROCESSED_DIR / "clinical_patients.parquet",
    }

    counts = {}
    with sqlite3.connect(DB_PATH) as conn:
        for table_name, parquet_path in tables.items():
            df = pd.read_parquet(parquet_path)
            df.to_sql(table_name, conn, if_exists="replace", index=False)
            counts[table_name] = len(df)

        cur = conn.cursor()
        # Indexes for fast lookups in rule engine & AI layer
        cur.execute("CREATE INDEX idx_usda_search ON usda_foods(search_text)")
        cur.execute("CREATE INDEX idx_daily_search ON daily_foods(search_text)")
        cur.execute("CREATE INDEX idx_recipes_cat ON turkish_recipes(category)")
        cur.execute("CREATE INDEX idx_recipes_search ON turkish_recipes(search_text)")
        cur.execute("CREATE INDEX idx_drug_norm ON drug_food_interactions(drug_name_norm)")
        cur.execute("CREATE INDEX idx_patients_disease ON clinical_patients(chronic_disease)")
        conn.commit()

    return counts


if __name__ == "__main__":
    res = build_sqlite_db()
    print("SQLite DB built:", res)
