import json
from pathlib import Path
import joblib
import pandas as pd
from scipy import sparse
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.multioutput import MultiOutputRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import BASE_DIR, PROCESSED_DIR

MODELS_DIR = BASE_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def _normalize_diet_label(label: str) -> str:
    s = str(label).strip().lower().replace("_", " ")
    if "low carb" in s:
        return "Low_Carb"
    if "low fat" in s:
        return "Low_Fat"
    if "low sodium" in s:
        return "Low_Sodium"
    if "high protein" in s:
        return "High_Protein"
    return "Balanced"


def train_diet_classifier_benchmark(patients: pd.DataFrame) -> dict:
    """3 farklı ML algoritmasını 5-Fold Stratified CV ile yarıştırıp en iyisini kaydeder."""
    df = patients.copy()
    df["target"] = df["diet_recommendation"].map(_normalize_diet_label)

    # Feature engineering: klinik risk oranları
    df["bmi_x_glucose"] = df["bmi"].fillna(25) * df["glucose_mg_dl"].fillna(95) / 100.0
    df["metabolic_risk_count"] = (
        (df["bmi"].fillna(0) >= 30).astype(int)
        + (df["glucose_mg_dl"].fillna(0) >= 126).astype(int)
        + (df["bp_systolic"].fillna(0) >= 140).astype(int)
        + (df["cholesterol_mg_dl"].fillna(0) >= 200).astype(int)
    )

    num_cols = [
        "age", "height_cm", "weight_kg", "bmi", "bp_systolic",
        "cholesterol_mg_dl", "glucose_mg_dl", "bmi_x_glucose", "metabolic_risk_count",
    ]
    cat_cols = ["gender", "chronic_disease", "allergies", "food_aversions"]

    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
        df[c] = df[c].fillna(df[c].median())
    for c in cat_cols:
        df[c] = df[c].fillna("None").astype(str)

    X = df[num_cols + cat_cols]
    y = df["target"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ]
    )

    candidates = {
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=250, max_depth=6, learning_rate=0.05, random_state=42
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=250, max_depth=14, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=250, max_depth=16, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    benchmark = {}
    best_name, best_score, best_pipe = None, -1.0, None

    for name, est in candidates.items():
        pipe = Pipeline([("prep", preprocessor), ("model", est)])
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1)
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        test_acc = float(accuracy_score(y_test, preds))
        test_f1 = float(f1_score(y_test, preds, average="macro"))
        cv_mean = float(cv_scores.mean())

        benchmark[name] = {
            "cv5_f1_macro": round(cv_mean, 4),
            "test_accuracy": round(test_acc, 4),
            "test_f1_macro": round(test_f1, 4),
        }
        if cv_mean > best_score:
            best_score = cv_mean
            best_name = name
            best_pipe = pipe

    joblib.dump(
        {
            "pipeline": best_pipe,
            "model_name": best_name,
            "num_cols": num_cols,
            "cat_cols": cat_cols,
            "classes": list(best_pipe.classes_),
        },
        MODELS_DIR / "diet_classifier.joblib",
    )

    return {
        "winner": best_name,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "benchmark": benchmark,
        "classes": list(best_pipe.classes_),
    }


def train_dash_constraint_regressor() -> dict:
    """10.000 satırlık klinik DASH kısıt veri setiyle günlük doymuş yağ, lif, sebze ve meyve hedeflerini öğrenir."""
    df = pd.read_parquet(PROCESSED_DIR / "diet_constraints.parquet").copy()

    num_cols = [
        "max_daily_calories_kcal",
        "max_daily_percentage_carbohydrates",
        "max_daily_percentage_fat",
        "max_daily_percentage_protein",
    ]
    cat_cols = ["dietary_preference"]
    target_cols = [
        "max_daily_saturated_fat_g",
        "min_daily_fiber_g",
        "min_daily_servings_of_vegetables",
        "min_daily_servings_of_fruit",
    ]

    df = df.dropna(subset=num_cols + target_cols).copy()
    df["dietary_preference"] = df["dietary_preference"].fillna("None").astype(str)

    X = df[num_cols + cat_cols]
    y = df[target_cols].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ]
    )

    reg = Pipeline(
        steps=[
            ("prep", preprocessor),
            (
                "model",
                MultiOutputRegressor(
                    HistGradientBoostingRegressor(max_iter=200, max_depth=6, learning_rate=0.06, random_state=42)
                ),
            ),
        ]
    )
    reg.fit(X_train, y_train)
    preds = reg.predict(X_test)

    per_target = {}
    for i, col in enumerate(target_cols):
        per_target[col] = {
            "mae": round(float(mean_absolute_error(y_test.iloc[:, i], preds[:, i])), 2),
            "r2": round(float(r2_score(y_test.iloc[:, i], preds[:, i])), 4),
        }

    joblib.dump(
        {"pipeline": reg, "num_cols": num_cols, "cat_cols": cat_cols, "target_cols": target_cols},
        MODELS_DIR / "dash_constraint_regressor.joblib",
    )

    return {"train_rows": len(X_train), "test_rows": len(X_test), "targets": per_target}


def train_recipe_recommender(recipes: pd.DataFrame) -> dict:
    df = recipes.copy()
    corpus = df["search_text"].fillna("").astype(str).tolist()
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=15000, sublinear_tf=True)
    tfidf_matrix = vectorizer.fit_transform(corpus)

    joblib.dump(
        {
            "vectorizer": vectorizer,
            "recipe_ids": df["recipe_id"].tolist(),
            "id_to_idx": {int(rid): i for i, rid in enumerate(df["recipe_id"].tolist())},
        },
        MODELS_DIR / "recipe_vectorizer.joblib",
    )
    sparse.save_npz(MODELS_DIR / "recipe_tfidf_matrix.npz", tfidf_matrix)
    return {"num_recipes": len(df), "vocab_size": len(vectorizer.vocabulary_)}


def train_clinical_case_retriever() -> dict:
    cases_path = PROCESSED_DIR / "clinical_cases.jsonl"
    cases = []
    with open(cases_path, "r", encoding="utf-8") as f:
        for line in f:
            cases.append(json.loads(line))

    texts = [c["content"] for c in cases]
    vec = TfidfVectorizer(ngram_range=(1, 2), max_features=10000, stop_words="english", sublinear_tf=True)
    mat = vec.fit_transform(texts)

    joblib.dump({"vectorizer": vec, "cases": cases}, MODELS_DIR / "case_retriever.joblib")
    sparse.save_npz(MODELS_DIR / "case_tfidf_matrix.npz", mat)
    return {"num_cases": len(cases), "vocab_size": len(vec.vocabulary_)}


def main() -> None:
    print("=== Gelismis Yapay Zeka Modelleri Egitiliyor (5-Fold CV Benchmark) ===")
    patients = pd.read_parquet(PROCESSED_DIR / "clinical_patients.parquet")
    recipes = pd.read_parquet(PROCESSED_DIR / "turkish_recipes.parquet")

    m1 = train_diet_classifier_benchmark(patients)
    print(f"[1/4] Diyet Siniflandirici Kazanan: {m1['winner']}")
    for name, sc in m1["benchmark"].items():
        print(f"      - {name:20s}: CV5 F1={sc['cv5_f1_macro']} | Test Acc={sc['test_accuracy']} | Test F1={sc['test_f1_macro']}")

    m2 = train_dash_constraint_regressor()
    sat_r2 = m2["targets"]["max_daily_saturated_fat_g"]["r2"]
    fib_r2 = m2["targets"]["min_daily_fiber_g"]["r2"]
    print(f"[2/4] Klinik DASH Kisit Regresyon : sat_fat R2={sat_r2} | fiber R2={fib_r2} ({m2['train_rows']} train)")

    m3 = train_recipe_recommender(recipes)
    print(f"[3/4] Turkce Tarif Vektor Modeli  : {m3['num_recipes']} tarif, {m3['vocab_size']} ozellik")

    m4 = train_clinical_case_retriever()
    print(f"[4/4] Klinik Vaka RAG Modeli      : {m4['num_cases']} vaka, {m4['vocab_size']} ozellik")

    metrics = {
        "diet_classifier": m1,
        "dash_constraint_regressor": m2,
        "recipe_recommender": m3,
        "case_retriever": m4,
    }
    with open(MODELS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print(f"=== Tum modeller guncellendi: {MODELS_DIR} ===")


if __name__ == "__main__":
    main()
