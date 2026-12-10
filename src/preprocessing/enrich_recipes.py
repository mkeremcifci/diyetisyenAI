import json
import re
import sqlite3
import pandas as pd
from src.config import PROCESSED_DIR, DB_PATH
from src.preprocessing.text_utils import normalize_search_text

# 100g başına besin değerleri (TürKomp & USDA Foundation Foods referanslı)
# Format: (kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg, potassium_mg, sat_fat_g, default_unit_g)
INGREDIENT_NUTRITION_100G = {
    # Et, Tavuk, Balık, Yumurta
    "tavuk gogsu": (165, 31.0, 0.0, 3.6, 0.0, 74, 256, 1.0, 150),
    "tavuk but": (209, 26.0, 0.0, 10.9, 0.0, 84, 240, 3.0, 150),
    "tavuk": (190, 27.0, 0.0, 8.5, 0.0, 80, 245, 2.4, 150),
    "hindi": (150, 29.0, 0.0, 3.5, 0.0, 70, 250, 1.0, 150),
    "kiyma": (250, 26.0, 0.0, 15.0, 0.0, 75, 318, 6.0, 100),
    "dana": (215, 26.0, 0.0, 12.0, 0.0, 65, 320, 4.8, 100),
    "kuzu": (258, 25.0, 0.0, 17.0, 0.0, 72, 310, 7.3, 100),
    "kusbasi": (220, 26.0, 0.0, 12.5, 0.0, 65, 320, 5.0, 100),
    "sucuk": (332, 18.0, 2.0, 28.0, 0.0, 1200, 260, 11.0, 30),
    "pastirma": (250, 29.0, 1.0, 14.0, 0.0, 1800, 300, 5.5, 20),
    "salam": (310, 14.0, 2.0, 27.0, 0.0, 1100, 220, 10.0, 25),
    "sosis": (300, 12.0, 3.0, 26.0, 0.0, 1050, 200, 9.5, 40),
    "somon": (208, 20.0, 0.0, 13.0, 0.0, 59, 363, 3.1, 150),
    "hamsi": (131, 20.0, 0.0, 4.8, 0.0, 104, 383, 1.3, 100),
    "ton baligi": (132, 28.0, 0.0, 1.3, 0.0, 247, 237, 0.3, 80),
    "balik": (160, 22.0, 0.0, 7.0, 0.0, 75, 340, 1.8, 150),
    "yumurta": (143, 12.6, 0.7, 9.5, 0.0, 142, 138, 3.1, 55),
    # Süt Ürünleri
    "sut": (50, 3.3, 4.8, 2.0, 0.0, 44, 150, 1.2, 200),
    "yogurt": (61, 3.5, 4.7, 3.3, 0.0, 46, 155, 2.1, 150),
    "suzme yogurt": (115, 6.5, 4.0, 8.0, 0.0, 55, 140, 5.0, 100),
    "beyaz peynir": (264, 14.2, 4.1, 21.3, 0.0, 917, 62, 14.9, 30),
    "kasar": (355, 25.0, 1.5, 27.5, 0.0, 700, 90, 17.5, 30),
    "lor": (110, 13.5, 3.0, 5.0, 0.0, 180, 100, 3.0, 40),
    "labne": (200, 5.5, 4.0, 18.0, 0.0, 280, 110, 11.5, 30),
    "peynir": (290, 18.0, 2.5, 23.0, 0.0, 750, 85, 14.5, 30),
    "krema": (340, 2.1, 2.8, 36.0, 0.0, 38, 75, 23.0, 100),
    "tereyagi": (717, 0.9, 0.1, 81.0, 0.0, 11, 24, 51.0, 15),
    "tere yagi": (717, 0.9, 0.1, 81.0, 0.0, 11, 24, 51.0, 15),
    # Yağlar & Kuruyemiş
    "zeytinyagi": (884, 0.0, 0.0, 100.0, 0.0, 2, 1, 14.0, 15),
    "siviyag": (884, 0.0, 0.0, 100.0, 0.0, 0, 0, 11.0, 15),
    "sivi yag": (884, 0.0, 0.0, 100.0, 0.0, 0, 0, 11.0, 15),
    "aycicek yagi": (884, 0.0, 0.0, 100.0, 0.0, 0, 0, 10.5, 15),
    "margarin": (717, 0.2, 0.7, 80.0, 0.0, 750, 25, 15.0, 15),
    "mayonez": (680, 1.0, 0.6, 75.0, 0.0, 635, 20, 12.0, 15),
    "ceviz": (654, 15.2, 13.7, 65.2, 6.7, 2, 441, 6.1, 20),
    "findik": (628, 15.0, 16.7, 60.8, 9.7, 0, 680, 4.5, 20),
    "badem": (579, 21.2, 21.6, 49.9, 12.5, 1, 733, 3.8, 20),
    "fistik": (567, 25.8, 16.1, 49.2, 8.5, 18, 705, 6.8, 20),
    "tahin": (595, 17.0, 21.0, 53.8, 9.3, 115, 414, 7.5, 20),
    "zeytin": (145, 1.0, 3.8, 15.3, 3.3, 1556, 42, 2.0, 20),
    # Tahıllar, Ekmek, Baklagiller
    "un": (364, 10.3, 76.3, 1.0, 2.7, 2, 107, 0.2, 120),
    "tam bugday unu": (340, 13.2, 72.0, 2.5, 10.7, 2, 363, 0.4, 120),
    "galeta unu": (395, 13.0, 72.0, 5.3, 4.5, 732, 196, 1.2, 30),
    "ekmek": (265, 9.0, 49.0, 3.2, 2.7, 490, 115, 0.7, 25),
    "yufka": (275, 8.5, 56.0, 1.5, 2.2, 450, 100, 0.3, 160),
    "pirinc": (365, 7.1, 80.0, 0.7, 1.3, 5, 115, 0.2, 180),
    "bulgur": (342, 12.3, 75.9, 1.3, 12.5, 17, 410, 0.2, 160),
    "makarna": (371, 13.0, 74.7, 1.5, 3.2, 6, 223, 0.3, 100),
    "eriste": (365, 12.5, 72.0, 2.5, 3.0, 20, 190, 0.5, 100),
    "sehriye": (365, 12.0, 75.0, 1.5, 3.0, 6, 180, 0.3, 50),
    "yulaf": (389, 16.9, 66.3, 6.9, 10.6, 2, 429, 1.2, 40),
    "irmik": (360, 12.7, 72.8, 1.1, 3.9, 1, 186, 0.2, 150),
    "nisasta": (381, 0.3, 91.3, 0.1, 0.9, 9, 3, 0.0, 20),
    "mercimek": (352, 24.6, 63.4, 1.1, 10.7, 6, 677, 0.2, 180),
    "nohut": (364, 19.3, 60.7, 6.0, 17.4, 24, 875, 0.6, 180),
    "kuru fasulye": (333, 23.6, 60.0, 0.8, 15.2, 24, 1406, 0.2, 180),
    "fasulye": (31, 1.8, 7.0, 0.2, 2.7, 6, 211, 0.0, 150),
    "bezelye": (81, 5.4, 14.5, 0.4, 5.1, 5, 244, 0.1, 120),
    "misir": (86, 3.3, 19.0, 1.4, 2.7, 15, 270, 0.2, 120),
    # Sebzeler
    "patates": (77, 2.0, 17.5, 0.1, 2.2, 6, 421, 0.0, 150),
    "sogan": (40, 1.1, 9.3, 0.1, 1.7, 4, 146, 0.0, 90),
    "sarimsak": (149, 6.4, 33.1, 0.5, 2.1, 17, 401, 0.1, 5),
    "domates": (18, 0.9, 3.9, 0.2, 1.2, 5, 237, 0.0, 120),
    "salca": (82, 4.3, 18.9, 0.5, 4.1, 980, 1014, 0.1, 20),
    "biber": (26, 0.9, 6.0, 0.3, 2.1, 4, 211, 0.0, 60),
    "kabak": (17, 1.2, 3.1, 0.3, 1.0, 8, 261, 0.1, 150),
    "patlican": (25, 1.0, 5.9, 0.2, 3.0, 2, 229, 0.0, 180),
    "havuc": (41, 0.9, 9.6, 0.2, 2.8, 69, 320, 0.0, 80),
    "ispanak": (23, 2.9, 3.6, 0.4, 2.2, 79, 558, 0.1, 100),
    "brokoli": (34, 2.8, 6.6, 0.4, 2.6, 33, 316, 0.1, 150),
    "karnabahar": (25, 1.9, 5.0, 0.3, 2.0, 30, 299, 0.1, 150),
    "lahana": (25, 1.3, 5.8, 0.1, 2.5, 18, 170, 0.0, 150),
    "pirasa": (61, 1.5, 14.2, 0.3, 1.8, 20, 180, 0.0, 120),
    "mantar": (22, 3.1, 3.3, 0.3, 1.0, 5, 318, 0.0, 100),
    "salatalik": (15, 0.7, 3.6, 0.1, 0.5, 2, 147, 0.0, 120),
    "marul": (15, 1.4, 2.9, 0.2, 1.3, 28, 194, 0.0, 50),
    "maydanoz": (36, 3.0, 6.3, 0.8, 3.3, 56, 554, 0.1, 25),
    "dereotu": (43, 3.5, 7.0, 1.1, 2.1, 61, 738, 0.1, 20),
    "limon": (29, 1.1, 9.3, 0.3, 2.8, 2, 138, 0.0, 50),
    # Şeker, Tatlandırıcı, Meyve
    "seker": (387, 0.0, 100.0, 0.0, 0.0, 1, 2, 0.0, 150),
    "bal": (304, 0.3, 82.4, 0.0, 0.2, 4, 52, 0.0, 20),
    "pekmez": (290, 0.5, 74.0, 0.1, 0.0, 35, 1000, 0.0, 20),
    "cikolata": (546, 4.9, 61.0, 31.0, 7.0, 24, 559, 18.5, 80),
    "kakao": (228, 19.6, 57.9, 13.7, 33.2, 21, 1524, 8.1, 20),
    "elma": (52, 0.3, 13.8, 0.2, 2.4, 1, 107, 0.0, 150),
    "muz": (89, 1.1, 22.8, 0.3, 2.6, 1, 358, 0.1, 120),
    "portakal": (47, 0.9, 11.8, 0.1, 2.4, 0, 181, 0.0, 150),
    "cilek": (32, 0.7, 7.7, 0.3, 2.0, 1, 153, 0.0, 150),
    "tuz": (0, 0.0, 0.0, 0.0, 0.0, 38758, 8, 0.0, 5),
    # Eksik sık geçen Türk malzemeleri, baharatlar, sıvılar ve veri yazım varyasyonları
    "su": (0, 0.0, 0.0, 0.0, 0.0, 4, 0, 0.0, 200),
    "maden suyu": (0, 0.0, 0.0, 0.0, 0.0, 15, 2, 0.0, 200),
    "soda": (0, 0.0, 0.0, 0.0, 0.0, 15, 2, 0.0, 200),
    "tereayagi": (717, 0.9, 0.1, 81.0, 0.0, 11, 24, 51.0, 15),
    "tereyag": (717, 0.9, 0.1, 81.0, 0.0, 11, 24, 51.0, 15),
    "terecagi": (717, 0.9, 0.1, 81.0, 0.0, 11, 24, 51.0, 15),
    "sarikmsak": (149, 6.4, 33.1, 0.5, 2.1, 17, 401, 0.1, 5),
    "kabartma tozu": (53, 0.0, 27.7, 0.0, 0.2, 10600, 20, 0.0, 10),
    "karbonat": (0, 0.0, 0.0, 0.0, 0.0, 27360, 0, 0.0, 5),
    "vanilya": (288, 0.1, 12.6, 0.1, 0.0, 9, 148, 0.0, 5),
    "maya": (325, 40.4, 41.2, 7.6, 26.9, 51, 955, 1.0, 10),
    "kekik": (276, 9.1, 63.9, 7.4, 37.0, 55, 814, 2.7, 3),
    "kimyon": (375, 17.8, 44.2, 22.3, 10.5, 168, 1788, 1.5, 3),
    "nane": (285, 19.9, 52.0, 6.0, 29.8, 344, 1924, 1.6, 3),
    "tarcin": (247, 4.0, 80.6, 1.2, 53.1, 10, 431, 0.3, 3),
    "kori": (325, 14.3, 55.8, 14.0, 53.2, 52, 1170, 1.6, 3),
    "sumak": (310, 5.0, 60.0, 10.0, 25.0, 40, 800, 1.5, 3),
    "zerdecal": (312, 9.7, 67.1, 3.3, 22.7, 27, 2080, 1.8, 3),
    "feslegen": (23, 3.2, 2.7, 0.6, 1.6, 4, 295, 0.0, 5),
    "defne yapragi": (313, 7.6, 75.0, 8.4, 26.3, 23, 529, 2.3, 1),
    "karanfil": (274, 6.0, 65.5, 13.0, 33.9, 277, 1020, 4.0, 1),
    "mahlep": (540, 20.0, 25.0, 40.0, 10.0, 10, 500, 4.0, 3),
    "susam": (573, 17.7, 23.4, 49.7, 11.8, 11, 468, 7.0, 10),
    "corek otu": (545, 20.0, 24.0, 38.0, 10.0, 20, 600, 5.0, 5),
    "hashas": (525, 18.0, 28.1, 41.6, 19.5, 26, 719, 4.5, 15),
    "sirke": (18, 0.0, 0.0, 0.0, 0.0, 2, 2, 0.0, 15),
    "nar eksisi": (260, 0.5, 65.0, 0.0, 0.0, 35, 300, 0.0, 15),
    "tursu": (12, 0.5, 2.4, 0.2, 1.0, 1200, 100, 0.0, 30),
    "semizotu": (20, 2.0, 3.4, 0.4, 1.5, 45, 494, 0.1, 100),
    "kereviz": (16, 0.7, 3.0, 0.2, 1.6, 80, 260, 0.0, 150),
    "enginar": (47, 3.3, 10.5, 0.2, 5.4, 94, 370, 0.0, 120),
    "pazi": (19, 1.8, 3.7, 0.2, 1.6, 213, 379, 0.0, 100),
    "bamya": (33, 1.9, 7.5, 0.2, 3.2, 7, 299, 0.0, 150),
    "pancar": (43, 1.6, 9.6, 0.2, 2.8, 78, 325, 0.0, 120),
    "roka": (25, 2.6, 3.7, 0.7, 1.6, 27, 369, 0.1, 40),
    "barbunya": (335, 21.0, 60.0, 1.2, 15.0, 18, 1350, 0.2, 150),
    "borulce": (336, 23.5, 60.0, 1.3, 10.6, 16, 1112, 0.3, 150),
    "tarhana": (350, 14.0, 65.0, 3.5, 6.0, 950, 350, 1.0, 30),
    "bugday": (339, 13.7, 71.2, 2.5, 10.7, 2, 363, 0.4, 150),
    "krem santi": (510, 4.0, 65.0, 26.0, 0.0, 180, 150, 20.0, 75),
    "ketcap": (112, 1.7, 25.8, 0.3, 0.3, 907, 315, 0.0, 20),
    "soya sosu": (53, 8.1, 4.9, 0.6, 0.8, 5493, 435, 0.1, 15),
    "biskuvi": (440, 7.0, 72.0, 14.0, 2.0, 350, 130, 5.0, 100),
    "et suyu": (15, 2.0, 0.5, 0.5, 0.0, 350, 80, 0.2, 200),
    "visne": (50, 1.0, 12.2, 0.3, 1.6, 3, 173, 0.1, 100),
    "cam fistigi": (673, 13.7, 13.1, 68.4, 3.7, 2, 597, 4.9, 15),
    "kus uzumu": (299, 3.1, 79.2, 0.5, 3.7, 11, 749, 0.1, 20),
    "uzum": (69, 0.7, 18.1, 0.2, 0.9, 2, 191, 0.1, 100),
    "kayisi": (48, 1.4, 11.1, 0.4, 2.0, 1, 259, 0.0, 100),
    "incir": (74, 0.8, 19.2, 0.3, 2.9, 1, 232, 0.1, 80),
    "hurma": (277, 1.8, 75.0, 0.2, 6.7, 1, 696, 0.0, 30),
    "avokado": (160, 2.0, 8.5, 14.7, 6.7, 7, 485, 2.1, 100),
    "garnitur": (65, 3.5, 12.0, 0.4, 3.5, 220, 200, 0.0, 150),
    "nescafe": (2, 0.1, 0.0, 0.0, 0.0, 2, 49, 0.0, 5),
}

UNIT_TO_GRAMS = {
    "gr": 1.0,
    "g": 1.0,
    "gram": 1.0,
    "kg": 1000.0,
    "ml": 1.0,
    "lt": 1000.0,
    "l": 1000.0,
    "litre": 1000.0,
    "su bardagi": 180.0,
    "cay bardagi": 95.0,
    "yemek kasigi": 15.0,
    "tatli kasigi": 6.0,
    "cay kasigi": 3.0,
    "paket": 50.0,
    "dilim": 25.0,
    "demet": 45.0,
    "dis": 4.0,
    "tutam": 1.5,
    "kase": 180.0,
    "fincan": 70.0,
    "kutu": 200.0,
}

HIGH_GI_KEYWORDS = [
    "beyaz un", "patates", "pirinc", "makarna", "eriste", "sehriye", "misir",
    "pogaca", "borek", "pide", "pizza", "milfoy", "galeta unu", "nisasta", "kuskus",
    "manti", "gozleme", "katmer", "bazlama", "lahmacun",
]

PASTRY_OR_FRIED_TITLE_KW = [
    "pogaca", "borek", "kizartma", "kizartmasi", "pisi", "lokma", "kek", "pasta",
    "kurabiye", "baklava", "tatli", "tatlisi", "helva", "pizza", "tost", "cips",
    "hamburger", "patates kizartmasi", "sufle", "muhallebi", "pudding", "profiterol",
    "manti", "gozleme", "katmer", "bazlama", "lahmacun", "pide",
]


def _parse_amount(val) -> float:
    if val is None:
        return 1.0
    if isinstance(val, (int, float)):
        return float(val) if val > 0 else 1.0
    s = str(val).strip().replace(",", ".")
    if "/" in s:
        try:
            a, b = s.split("/", 1)
            return float(a) / float(b)
        except Exception:
            return 1.0
    m = re.search(r"\d+(\.\d+)?", s)
    return float(m.group(0)) if m else 1.0


def _parse_servings(val) -> float:
    if val is None or pd.isna(val):
        return 4.0
    nums = re.findall(r"\d+", str(val))
    if not nums:
        return 4.0
    vals = [float(x) for x in nums if 1 <= float(x) <= 24]
    if not vals:
        return 4.0
    return sum(vals) / len(vals)


def _match_ingredient(ing_norm: str):
    # Longest key match first for specificity (e.g. "tavuk gogsu" before "tavuk")
    for key in sorted(INGREDIENT_NUTRITION_100G.keys(), key=len, reverse=True):
        if key in ing_norm:
            return key, INGREDIENT_NUTRITION_100G[key]
    return None, None


def enrich_recipes() -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED_DIR / "turkish_recipes.parquet")

    est_kcal, est_pro, est_cho, est_fat = [], [], [], []
    est_fib, est_sod, est_pot, est_sat = [], [], [], []
    high_gi_flags, pastry_fried_flags, health_scores = [], [], []
    matched_ratios = []

    for _, row in df.iterrows():
        ings = json.loads(row["ingredients_json"]) if row["ingredients_json"] else []
        servings = _parse_servings(row["servings"])

        tot = [0.0] * 8  # kcal, pro, cho, fat, fib, sod, pot, sat
        matched_cnt = 0

        for item in ings:
            name_norm = normalize_search_text(item.get("isim", ""))
            if not name_norm:
                continue
            key, nut = _match_ingredient(name_norm)
            if not nut:
                continue
            matched_cnt += 1
            amt = _parse_amount(item.get("miktar"))
            unit_norm = normalize_search_text(item.get("birim") or "")

            if unit_norm in UNIT_TO_GRAMS:
                grams = amt * UNIT_TO_GRAMS[unit_norm]
            elif "adet" in unit_norm or "tane" in unit_norm or not unit_norm:
                grams = amt * nut[8]
            else:
                grams = amt * nut[8]

            # Sanity cap per ingredient to avoid broken recipe text (e.g. "500 adet" instead of "500 gr")
            if grams > 2000 and key not in ("su", "sut"):
                grams = min(grams, 500.0)
            if key == "tuz":
                grams = min(grams, 10.0)

            factor = grams / 100.0
            for i in range(8):
                tot[i] += nut[i] * factor

        # Per portion values
        per = [round(x / servings, 1) for x in tot]
        kcal, pro, cho, fat, fib, sod, pot, sat = per

        # High GI & Pastry/Fried detection
        title_norm = row["title_norm"]
        search_text = row["search_text"]
        methods_norm = normalize_search_text(row["cooking_methods"])

        is_pastry_fried = (
            row["category"] == "tatlı"
            or "kizartma" in methods_norm
            or any(kw in title_norm for kw in PASTRY_OR_FRIED_TITLE_KW)
        )
        is_high_gi = is_pastry_fried or any(kw in search_text for kw in HIGH_GI_KEYWORDS)

        # Clinical Healthiness Score (0-100)
        score = 65.0
        if any(m in methods_norm for m in ("firin", "haslama", "izgara", "buhar")):
            score += 10
        if "kizartma" in methods_norm or "kizartma" in title_norm:
            score -= 25
        if is_pastry_fried:
            score -= 22
        if row["has_added_sugar"]:
            score -= 18
        if fib >= 4.0:
            score += 10
        if pro >= 15.0:
            score += 8
        if sat > 8.0:
            score -= 12
        if sod > 800.0:
            score -= 10
        if kcal > 650.0:
            score -= 10
        if row["category"] in ("çorba", "salata"):
            score += 5
        score = round(max(5.0, min(100.0, score)), 1)

        est_kcal.append(kcal)
        est_pro.append(pro)
        est_cho.append(cho)
        est_fat.append(fat)
        est_fib.append(fib)
        est_sod.append(sod)
        est_pot.append(pot)
        est_sat.append(sat)
        high_gi_flags.append(bool(is_high_gi))
        pastry_fried_flags.append(bool(is_pastry_fried))
        health_scores.append(score)
        matched_ratios.append(round(matched_cnt / max(1, len(ings)), 2))

    df["est_kcal"] = est_kcal
    df["est_protein_g"] = est_pro
    df["est_carbs_g"] = est_cho
    df["est_fat_g"] = est_fat
    df["est_fiber_g"] = est_fib
    df["est_sodium_mg"] = est_sod
    df["est_potassium_mg"] = est_pot
    df["est_sat_fat_g"] = est_sat
    df["high_gi_risk"] = high_gi_flags
    df["is_pastry_or_fried"] = pastry_fried_flags
    df["health_score"] = health_scores
    df["nutrition_coverage"] = matched_ratios

    out_path = PROCESSED_DIR / "turkish_recipes.parquet"
    df.to_parquet(out_path, index=False)

    # Update SQLite table + indexes
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("turkish_recipes", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_recipes_cat ON turkish_recipes(category)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_recipes_search ON turkish_recipes(search_text)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_recipes_health ON turkish_recipes(health_score)")
        conn.commit()

    return df


if __name__ == "__main__":
    df = enrich_recipes()
    print(f"Enriched {len(df)} recipes | avg nutrition coverage: {df['nutrition_coverage'].mean():.2%}")
    print("\nÖrnek yüksek sağlık skorlu ana yemekler:")
    sample = df[(df["category"] == "ana yemek") & (df["est_kcal"].between(150, 500))].sort_values("health_score", ascending=False).head(8)
    print(sample[["title", "est_kcal", "est_protein_g", "est_carbs_g", "est_fat_g", "est_fiber_g", "health_score", "high_gi_risk"]].to_string(index=False))
    print("\nÖrnek düşük sağlık skorlu (poğaça/kızartma) tarifler:")
    bad = df[df["is_pastry_or_fried"]].sort_values("health_score").head(5)
    print(bad[["title", "category", "est_kcal", "health_score", "is_pastry_or_fried"]].to_string(index=False))
