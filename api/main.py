import json
import sqlite3
from collections import Counter
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.config import BASE_DIR, DB_PATH
from src.rules.models import PatientProfile, BloodValues
from src.rules.drug_checker import TR_DRUG_ALIASES
from src.ai.predictor import DietAI, generate_homework_report_md

app = FastAPI(title="Diyetisyen Yapay Zeka API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

ai_engine = DietAI()

DISEASE_OPTIONS = [
    "Tip 2 Diyabet",
    "Tip 1 Diyabet",
    "İnsülin Direnci",
    "Hipertansiyon",
    "Hiperlipidemi / Yüksek Kolesterol",
    "Obezite",
    "Kronik Böbrek Hastalığı",
    "Gut / Yüksek Ürik Asit",
    "Demir Eksikliği Anemisi",
    "Hipotiroidi",
    "Karaciğer Yağlanması (NAFLD)",
    "PKOS (Polikistik Over Sendromu)",
    "Çölyak Hastalığı",
    "Reflü / Gastrit",
    "Kalp-Damar Hastalığı",
]

ALLERGY_OPTIONS = [
    "Gluten",
    "Laktoz / Süt Ürünleri",
    "Kuruyemiş / Fıstık",
    "Yumurta",
    "Balık / Deniz Ürünleri",
]


def _load_options_cache() -> dict:
    # 1. İlaç listesi: 105+ Türk marka adı (etken maddesiyle) + DrugBank 6.0 etken maddeleri
    drug_items = []
    seen = set()
    for brand, generic in sorted(TR_DRUG_ALIASES.items()):
        label = f"{brand.title()} ({generic.title()})"
        drug_items.append({"value": brand.title(), "label": label})
        seen.add(generic.lower())

    with sqlite3.connect(DB_PATH) as conn:
        for (name,) in conn.execute("SELECT drug_name FROM drug_food_interactions ORDER BY drug_name"):
            if name and name.lower() not in seen:
                drug_items.append({"value": name, "label": name})
                seen.add(name.lower())

        # 2. En sık geçen Türkçe yemek/malzeme seçenekleri
        ing_counter = Counter()
        for (ings_str,) in conn.execute("SELECT ingredient_names FROM turkish_recipes"):
            if not ings_str:
                continue
            for part in ings_str.split(","):
                p = part.strip()
                if 2 <= len(p) <= 28:
                    ing_counter[p] += 1

    # Temel baharat/tuz/su dışındaki en sık 140 malzeme + popüler Türk yemekleri
    skip = {"tuz", "su", "sıcak su", "ılık su", "karabiber", "sıvı yağ", "sıvıyağ", "kabartma tozu", "vanilya", "karbonat"}
    food_options = [
        k.capitalize()
        for k, _ in ing_counter.most_common(170)
        if k not in skip
    ][:140]

    return {
        "hastaliklar": DISEASE_OPTIONS,
        "alerjiler": ALLERGY_OPTIONS,
        "ilaclar": drug_items,
        "yemekler": sorted(set(food_options)),
    }


OPTIONS_CACHE = _load_options_cache()


class BloodValuesIn(BaseModel):
    aclik_glukoz: Optional[float] = None
    hba1c: Optional[float] = None
    total_kolesterol: Optional[float] = None
    ldl: Optional[float] = None
    hdl: Optional[float] = None
    trigliserid: Optional[float] = None
    tansiyon_sistolik: Optional[float] = None
    tansiyon_diyastolik: Optional[float] = None
    potasyum: Optional[float] = None
    sodyum: Optional[float] = None
    urik_asit: Optional[float] = None
    ferritin: Optional[float] = None
    hemoglobin: Optional[float] = None
    b12: Optional[float] = None
    d_vitamini: Optional[float] = None
    kreatinin: Optional[float] = None
    egfr: Optional[float] = None
    ure: Optional[float] = None
    pt_inr: Optional[float] = None
    tsh: Optional[float] = None


class AnalyzeRequest(BaseModel):
    ad_soyad: str = "Hasta Vaka"
    yas: int = Field(..., ge=10, le=110)
    cinsiyet: str = "kadin"
    boy_cm: float = Field(..., ge=100, le=230)
    kilo_kg: float = Field(..., ge=25, le=250)
    aktivite_duzeyi: str = "hafif"
    hedef: str = "kilo_verme"
    hastaliklar: list[str] = Field(default_factory=list)
    ilaclar: list[str] = Field(default_factory=list)
    kan_degerleri: BloodValuesIn = Field(default_factory=BloodValuesIn)
    alerjiler: list[str] = Field(default_factory=list)
    sevdigi_yemekler: list[str] = Field(default_factory=list)
    sevmedigi_yemekler: list[str] = Field(default_factory=list)
    diyet_tercihi: str = "normal"
    gunluk_insulin_dozu: Optional[float] = None


@app.get("/api/health")
def health():
    return {"status": "ok", "model": "DietAI v2.0"}


@app.get("/api/options")
def get_options():
    return OPTIONS_CACHE


@app.get("/api/metrics")
def get_metrics():
    metrics_path = BASE_DIR / "models" / "metrics.json"
    with open(metrics_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    patient = PatientProfile(
        ad_soyad=req.ad_soyad,
        yas=req.yas,
        cinsiyet=req.cinsiyet,
        boy_cm=req.boy_cm,
        kilo_kg=req.kilo_kg,
        aktivite_duzeyi=req.aktivite_duzeyi,
        hedef=req.hedef,
        hastaliklar=req.hastaliklar,
        ilaclar=req.ilaclar,
        kan_degerleri=BloodValues(**req.kan_degerleri.model_dump()),
        alerjiler=req.alerjiler,
        sevdigi_yemekler=req.sevdigi_yemekler,
        sevmedigi_yemekler=req.sevmedigi_yemekler,
        diyet_tercihi=req.diyet_tercihi,
        gunluk_insulin_dozu=req.gunluk_insulin_dozu,
    )
    plan = ai_engine.build_full_plan(patient)
    report_md = generate_homework_report_md(plan)
    return {"plan": plan, "report_md": report_md}
