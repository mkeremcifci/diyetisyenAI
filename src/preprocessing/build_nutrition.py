import pandas as pd
from src.config import USDA_DIR, DAILY_FOOD_CSV, PROCESSED_DIR
from src.preprocessing.text_utils import normalize_search_text, clean_whitespace

# Clinically critical USDA Nutrient IDs
NUTRIENT_MAP = {
    1008: "energy_kcal_1008",
    2047: "energy_kcal_2047",
    2048: "energy_kcal_2048",
    1003: "protein_g",
    1004: "fat_g",
    1005: "carbs_g",
    1079: "fiber_g",
    1063: "sugar_1063_g",
    2000: "sugar_2000_g",
    1258: "saturated_fat_g",
    1253: "cholesterol_mg",
    1093: "sodium_mg",
    1092: "potassium_mg",
    1087: "calcium_mg",
    1089: "iron_mg",
    1091: "phosphorus_mg",
    1114: "vitamin_d_ug",
    1178: "vitamin_b12_ug",
    1177: "folate_ug",
    1185: "vitamin_k_ug",
}


def build_usda_foods() -> pd.DataFrame:
    food = pd.read_csv(USDA_DIR / "food.csv", low_memory=False)
    foundation = food[food["data_type"] == "foundation_food"].copy()

    cat = pd.read_csv(USDA_DIR / "food_category.csv")
    foundation = foundation.merge(
        cat[["id", "description"]].rename(columns={"id": "food_category_id", "description": "category"}),
        on="food_category_id",
        how="left",
    )

    fn = pd.read_csv(USDA_DIR / "food_nutrient.csv", usecols=["fdc_id", "nutrient_id", "amount"], low_memory=False)
    fn = fn[fn["fdc_id"].isin(foundation["fdc_id"]) & fn["nutrient_id"].isin(NUTRIENT_MAP.keys())].copy()
    fn["col"] = fn["nutrient_id"].map(NUTRIENT_MAP)

    pivoted = fn.pivot_table(index="fdc_id", columns="col", values="amount", aggfunc="mean").reset_index()

    # Coalesce energy & sugar columns
    for col in ["energy_kcal_1008", "energy_kcal_2047", "energy_kcal_2048", "sugar_1063_g", "sugar_2000_g"]:
        if col not in pivoted.columns:
            pivoted[col] = pd.NA

    pivoted["calories_kcal"] = (
        pivoted["energy_kcal_1008"]
        .combine_first(pivoted["energy_kcal_2047"])
        .combine_first(pivoted["energy_kcal_2048"])
    )
    pivoted["sugar_g"] = pivoted["sugar_2000_g"].combine_first(pivoted["sugar_1063_g"])
    pivoted = pivoted.drop(
        columns=["energy_kcal_1008", "energy_kcal_2047", "energy_kcal_2048", "sugar_1063_g", "sugar_2000_g"]
    )

    # Default portion info
    portion = pd.read_csv(USDA_DIR / "food_portion.csv", low_memory=False)
    unit = pd.read_csv(USDA_DIR / "measure_unit.csv")
    portion = portion[portion["fdc_id"].isin(foundation["fdc_id"])].merge(
        unit.rename(columns={"id": "measure_unit_id", "name": "unit_name"}),
        on="measure_unit_id",
        how="left",
    )
    portion = portion.sort_values(["fdc_id", "seq_num"]).drop_duplicates("fdc_id", keep="first")
    portion["default_portion"] = (
        portion["amount"].fillna(1).astype(str)
        + " "
        + portion["unit_name"].fillna(portion["modifier"].fillna("serving")).astype(str)
    ).map(clean_whitespace)
    portion_small = portion[["fdc_id", "default_portion", "gram_weight"]].rename(
        columns={"gram_weight": "default_portion_g"}
    )

    df = (
        foundation[["fdc_id", "description", "category"]]
        .rename(columns={"description": "food_name"})
        .merge(pivoted, on="fdc_id", how="left")
        .merge(portion_small, on="fdc_id", how="left")
    )
    df["food_name"] = df["food_name"].map(clean_whitespace)
    df["category"] = df["category"].fillna("Other").map(clean_whitespace)
    df["search_text"] = (df["food_name"] + " " + df["category"]).map(normalize_search_text)

    # Round numeric columns cleanly
    num_cols = [c for c in df.columns if c not in {"fdc_id", "food_name", "category", "default_portion", "search_text"}]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").round(2)

    out_path = PROCESSED_DIR / "usda_foods.parquet"
    df.to_parquet(out_path, index=False)
    return df


def build_daily_foods() -> pd.DataFrame:
    df = pd.read_csv(DAILY_FOOD_CSV)
    rename_map = {
        "Food_Item": "food_name",
        "Category": "category",
        "Calories (kcal)": "calories_kcal",
        "Protein (g)": "protein_g",
        "Carbohydrates (g)": "carbs_g",
        "Fat (g)": "fat_g",
        "Fiber (g)": "fiber_g",
        "Sugars (g)": "sugar_g",
        "Sodium (mg)": "sodium_mg",
        "Cholesterol (mg)": "cholesterol_mg",
        "Meal_Type": "meal_type",
        "Water_Intake (ml)": "water_intake_ml",
    }
    df = df.rename(columns=rename_map)
    df["food_name"] = df["food_name"].map(clean_whitespace)
    df["category"] = df["category"].fillna("Other").map(clean_whitespace)
    df["meal_type"] = df["meal_type"].fillna("General").map(clean_whitespace)
    df = df.drop_duplicates(subset=["food_name", "meal_type"]).reset_index(drop=True)
    df["search_text"] = (df["food_name"] + " " + df["category"] + " " + df["meal_type"]).map(normalize_search_text)

    out_path = PROCESSED_DIR / "daily_foods.parquet"
    df.to_parquet(out_path, index=False)
    return df


if __name__ == "__main__":
    u = build_usda_foods()
    d = build_daily_foods()
    print(f"USDA foods: {len(u)} rows | Daily foods: {len(d)} rows")
