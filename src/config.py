from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "dataset"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "data" / "diyetisyen.db"

# Raw dataset paths
USDA_DIR = RAW_DIR / "FoodData_Central_foundation_food_csv_2026-10-29"
DAILY_FOOD_CSV = RAW_DIR / "daily_food_nutrition.csv"
RECIPES_JSON = RAW_DIR / "recipes_groq_cleaned.json"
DRUG_FOOD_JSON = RAW_DIR / "Drug to Food interactions Dataset.json"
PERSONALIZED_DIET_CSV = (
    RAW_DIR / "Personalized-Medical-Diet Recommendations-ziya" / "Personalized_Diet_Recommendations.csv"
)
DIET_REC_CSV = RAW_DIR / "Diet-Recommendations-Dataset-ziya" / "diet_recommendations_dataset.csv"
REASONING_DIET_CSV = RAW_DIR / "diet-planning" / "reasoning-dataset.csv"
ISSAI_CASES_DIR = RAW_DIR / "LLM_for_Dietary_Recommendation_System" / "Cases_and_Responses"
MEAL_PLAN_PARQUET_DIR = RAW_DIR / "nutritionist-meal-planning-dataset"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
