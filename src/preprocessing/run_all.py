from src.config import PROCESSED_DIR, DB_PATH
from src.preprocessing.build_nutrition import build_usda_foods, build_daily_foods
from src.preprocessing.build_recipes import build_recipes
from src.preprocessing.build_drug_food import build_drug_food
from src.preprocessing.build_clinical import (
    build_clinical_patients,
    build_issai_cases,
    build_diet_constraints,
    build_meal_plan_examples,
)
from src.preprocessing.build_database import build_sqlite_db


def main() -> None:
    print("=== Veri Onisleme Pipeline Basliyor ===")

    usda = build_usda_foods()
    print(f"[1/6] USDA Foundation Foods     : {len(usda):,} besin -> usda_foods.parquet")

    daily = build_daily_foods()
    print(f"[2/6] Daily Food Nutrition      : {len(daily):,} besin -> daily_foods.parquet")

    recipes = build_recipes()
    print(f"[3/6] Turkce Yemek Tarifleri    : {len(recipes):,} tarif -> turkish_recipes.parquet")

    dfi = build_drug_food()
    print(f"[4/6] Ilac-Besin Etkilesimleri  : {len(dfi):,} ilac  -> drug_food_interactions.parquet")

    patients = build_clinical_patients()
    cases_n = build_issai_cases()
    constraints = build_diet_constraints()
    examples_n = build_meal_plan_examples()
    print(
        f"[5/6] Klinik & Plan Verileri    : {len(patients):,} hasta, {cases_n:,} vaka, "
        f"{len(constraints):,} kisit, {examples_n:,} JSON ornek"
    )

    db_counts = build_sqlite_db()
    print(f"[6/6] SQLite Veritabani         : {DB_PATH.name} ({sum(db_counts.values()):,} toplam kayit)")
    print(f"=== Tamamlandi! Cikti klasoru: {PROCESSED_DIR} ===")


if __name__ == "__main__":
    main()
