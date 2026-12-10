import random
from typing import Optional
from src.preprocessing.text_utils import normalize_search_text

DAYS_TR = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# Klinik uyumlu, çeşitli Türk kahvaltı modülleri (kcal, pro, cho, fat, fib, sod)
BREAKFAST_OPTIONS = [
    {
        "id": "bf_klasik_peynir",
        "ad": "1 haşlanmış yumurta, 1 dilim (30 g) az tuzlu beyaz peynir, 5 adet az tuzlu zeytin, söğüş domates-salatalık-yeşillik",
        "kcal": 215, "pro": 12.5, "cho": 5.0, "fat": 16.0, "fib": 2.0, "sod": 390,
        "dairy": True, "egg": True, "nuts": False, "gluten": False, "vegan": False, "high_k": False, "vit_k": True, "reflux": True,
    },
    {
        "id": "bf_lorlu_menemen",
        "ad": "1 yumurtalı ve 2 yemek kaşığı lor peynirli yağsız menemen, 2 tam ceviz, söğüş salatalık",
        "kcal": 240, "pro": 14.0, "cho": 6.5, "fat": 17.5, "fib": 2.5, "sod": 240,
        "dairy": True, "egg": True, "nuts": True, "gluten": False, "vegan": False, "high_k": False, "vit_k": False, "reflux": True,
    },
    {
        "id": "bf_yulaf_kase",
        "ad": "3 yemek kaşığı yulaf ezmesi + 1 su bardağı yarım yağlı süt/yoğurt + tarçın + 1 küçük yeşil elma",
        "kcal": 255, "pro": 11.0, "cho": 37.0, "fat": 6.5, "fib": 6.0, "sod": 95,
        "dairy": True, "egg": False, "nuts": False, "gluten": True, "vegan": False, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_lor_zeytinyagi",
        "ad": "3 yemek kaşığı (60 g) az tuzlu lor/çökelek peyniri, 1 tatlı kaşığı zeytinyağı + kekik, salatalık-biber",
        "kcal": 180, "pro": 10.5, "cho": 6.0, "fat": 12.0, "fib": 2.5, "sod": 170,
        "dairy": True, "egg": False, "nuts": False, "gluten": False, "vegan": False, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_sebzeli_omlet",
        "ad": "1 yumurtalı biber-domatesli sebzeli omlet (1 tatlı kaşığı zeytinyağı ile), 1 dilim (30 g) az tuzlu peynir, yeşillik",
        "kcal": 230, "pro": 12.0, "cho": 5.5, "fat": 17.5, "fib": 2.0, "sod": 360,
        "dairy": True, "egg": True, "nuts": False, "gluten": False, "vegan": False, "high_k": False, "vit_k": True, "reflux": True,
    },
    {
        "id": "bf_labne_ceviz",
        "ad": "2 yemek kaşığı az yağlı labne/süzme yoğurt, 2 tam ceviz, 1 haşlanmış yumurta, söğüş salatalık",
        "kcal": 245, "pro": 11.5, "cho": 5.0, "fat": 19.5, "fib": 2.0, "sod": 220,
        "dairy": True, "egg": True, "nuts": True, "gluten": False, "vegan": False, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_tost_ayran",
        "ad": "1 dilim (30 g) az yağlı kaşar/beyaz peynirli yağsız tost, söğüş salatalık-biber",
        "kcal": 185, "pro": 10.0, "cho": 4.5, "fat": 13.5, "fib": 1.8, "sod": 340,
        "dairy": True, "egg": False, "nuts": False, "gluten": True, "vegan": False, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_avokado_yumurta",
        "ad": "1 haşlanmış yumurta, 1/4 avokado (limonlu), 5 adet zeytin, söğüş salatalık",
        "kcal": 205, "pro": 7.5, "cho": 6.5, "fat": 16.5, "fib": 4.0, "sod": 210,
        "dairy": False, "egg": True, "nuts": False, "gluten": False, "vegan": False, "high_k": True, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_sutsuz_menemen",
        "ad": "1 yumurtalı bol biber-domatesli menemen (1 tatlı kaşığı zeytinyağı), 5 zeytin, söğüş salatalık",
        "kcal": 195, "pro": 7.5, "cho": 6.0, "fat": 15.5, "fib": 2.5, "sod": 240,
        "dairy": False, "egg": True, "nuts": False, "gluten": False, "vegan": False, "high_k": False, "vit_k": False, "reflux": True,
    },
    {
        "id": "bf_zeytin_ezmesi_ceviz",
        "ad": "1 tatlı kaşığı az tuzlu zeytin ezmesi, 2 tam ceviz, 1 haşlanmış yumurta, söğüş salatalık",
        "kcal": 225, "pro": 8.5, "cho": 5.5, "fat": 18.5, "fib": 2.5, "sod": 260,
        "dairy": False, "egg": True, "nuts": True, "gluten": False, "vegan": False, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_bitkisel_yulaf",
        "ad": "3 yemek kaşığı yulaf ezmesi + 1 su bardağı şekersiz badem sütü + tarçın + 1 küçük yeşil elma",
        "kcal": 230, "pro": 6.5, "cho": 36.0, "fat": 6.5, "fib": 6.5, "sod": 85,
        "dairy": False, "egg": False, "nuts": True, "gluten": True, "vegan": True, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_fistik_ezmesi",
        "ad": "1 tatlı kaşığı şekersiz fıstık/badem ezmesi + 1 küçük elma dilimleri + 5 zeytin, söğüş salatalık",
        "kcal": 210, "pro": 5.5, "cho": 18.0, "fat": 13.0, "fib": 4.0, "sod": 160,
        "dairy": False, "egg": False, "nuts": True, "gluten": False, "vegan": True, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_zeytin_avokado_vegan",
        "ad": "1/4 avokado (limonlu ve kekikli), 6 adet az tuzlu zeytin, 1 yemek kaşığı kabak çekirdeği, salatalık",
        "kcal": 215, "pro": 5.0, "cho": 7.5, "fat": 18.0, "fib": 4.5, "sod": 220,
        "dairy": False, "egg": False, "nuts": False, "gluten": False, "vegan": True, "high_k": True, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_humus_vegan",
        "ad": "2 yemek kaşığı ev yapımı humus + 5 zeytin, söğüş salatalık-biber",
        "kcal": 190, "pro": 6.0, "cho": 13.0, "fat": 12.5, "fib": 4.0, "sod": 240,
        "dairy": False, "egg": False, "nuts": False, "gluten": False, "vegan": True, "high_k": False, "vit_k": False, "reflux": False,
    },
    {
        "id": "bf_karabugday_kabakcek_vegan",
        "ad": "2 yemek kaşığı haşlanmış karabuğday/kinoa + 1 tatlı kaşığı zeytinyağı + 1 yemek kaşığı çiğ kabak çekirdeği, 5 az tuzlu zeytin, söğüş salatalık",
        "kcal": 210, "pro": 6.0, "cho": 15.0, "fat": 14.0, "fib": 3.5, "sod": 180,
        "dairy": False, "egg": False, "nuts": False, "gluten": False, "vegan": True, "high_k": False, "vit_k": False, "reflux": False,
    },
]

SNACK_OPTIONS = [
    {"id": "sn_elma_kefir", "ad": "1 küçük yeşil elma + 1 su bardağı yarım yağlı kefir/yoğurt", "kcal": 155, "pro": 7.0, "cho": 22.0, "fat": 4.0, "fib": 3.5, "sod": 90, "dairy": True, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_armut_badem", "ad": "1 orta boy armut + 8 çiğ badem", "kcal": 145, "pro": 3.0, "cho": 21.0, "fat": 6.0, "fib": 5.5, "sod": 5, "dairy": False, "nuts": True, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_ayran_ceviz", "ad": "1 su bardağı az tuzlu ayran + 2 tam ceviz", "kcal": 160, "pro": 6.5, "cho": 7.5, "fat": 11.5, "fib": 1.5, "sod": 180, "dairy": True, "nuts": True, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_cilek_yogurt", "ad": "1 kase çilek + 3 yemek kaşığı yarım yağlı yoğurt", "kcal": 115, "pro": 4.5, "cho": 15.0, "fat": 3.5, "fib": 3.0, "sod": 50, "dairy": True, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_portakal_findik", "ad": "1 orta boy portakal + 10 çiğ fındık", "kcal": 150, "pro": 3.0, "cho": 18.0, "fat": 7.5, "fib": 4.5, "sod": 5, "dairy": False, "nuts": True, "gluten": False, "high_k": False, "reflux": True},
    {"id": "sn_elma_kabakcek", "ad": "1 küçük elma + 1 yemek kaşığı çiğ kabak çekirdeği", "kcal": 135, "pro": 4.0, "cho": 17.0, "fat": 6.0, "fib": 3.5, "sod": 5, "dairy": False, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_armut_kabakcek", "ad": "1 orta boy armut + 1 yemek kaşığı çiğ kabak çekirdeği", "kcal": 140, "pro": 4.0, "cho": 19.0, "fat": 5.5, "fib": 4.5, "sod": 5, "dairy": False, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_kefir_tarcin", "ad": "1 su bardağı sade kefir + tarçın", "kcal": 110, "pro": 6.5, "cho": 9.5, "fat": 5.0, "fib": 0.0, "sod": 95, "dairy": True, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_leblebi_elma", "ad": "1 küçük yeşil elma + 2 yemek kaşığı sarı leblebi", "kcal": 135, "pro": 4.5, "cho": 24.0, "fat": 1.5, "fib": 4.5, "sod": 15, "dairy": False, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
    {"id": "sn_mandalina_ceviz", "ad": "2 adet mandalina + 2 tam ceviz", "kcal": 155, "pro": 3.0, "cho": 17.0, "fat": 9.0, "fib": 3.0, "sod": 5, "dairy": False, "nuts": True, "gluten": False, "high_k": False, "reflux": True},
    {"id": "sn_yogurt_yulaf", "ad": "4 yemek kaşığı yarım yağlı yoğurt + 1 yemek kaşığı yulaf + tarçın", "kcal": 125, "pro": 6.0, "cho": 13.0, "fat": 5.0, "fib": 1.5, "sod": 60, "dairy": True, "nuts": False, "gluten": True, "high_k": False, "reflux": False},
    {"id": "sn_seftali_kabakcek", "ad": "1 orta boy şeftali + 1 yemek kaşığı çiğ kabak çekirdeği", "kcal": 130, "pro": 4.0, "cho": 16.0, "fat": 5.5, "fib": 3.0, "sod": 5, "dairy": False, "nuts": False, "gluten": False, "high_k": False, "reflux": False},
]

SAFE_FALLBACK_BREAKFAST = {
    "id": "bf_safe_neutral",
    "ad": "Kısıtlara uygun sade kahvaltı tabağı (mevsim sebzesi + 1 tatlı kaşığı zeytinyağı + izinli protein/tahıl)",
    "kcal": 190, "pro": 6.0, "cho": 15.0, "fat": 12.0, "fib": 3.0, "sod": 120,
    "dairy": False, "egg": False, "nuts": False, "gluten": False, "vegan": True, "high_k": False, "vit_k": False, "reflux": False,
}

SAFE_FALLBACK_SNACK = {
    "id": "sn_safe_neutral",
    "ad": "1 porsiyon kısıtlara uygun taze meyve + 1 yemek kaşığı çiğ ayçekirdeği/kabak çekirdeği",
    "kcal": 130, "pro": 3.5, "cho": 16.0, "fat": 5.5, "fib": 3.0, "sod": 5,
    "dairy": False, "nuts": False, "gluten": False, "high_k": False, "reflux": False,
}

SAFE_FALLBACK_MAIN = {
    "recipe_id": -1,
    "tarif_adi": "Kısıtlara Uygun Zeytinyağlı Sebze / Izgara Protein Tabağı",
    "kategori": "ana yemek",
    "pisirme_yontemi": "haşlama/ızgara",
    "malzemeler": "",
    "est_kcal": 260.0,
    "est_protein_g": 16.0,
    "est_carbs_g": 20.0,
    "est_fat_g": 12.0,
    "est_fiber_g": 5.0,
    "est_sodium_mg": 250.0,
    "est_potassium_mg": 300.0,
    "est_sat_fat_g": 2.5,
    "health_score": 80.0,
    "ml_benzerlik_skoru": 0.5,
}

BREAD_SLICE = {"kcal": 68, "pro": 2.5, "cho": 14.0, "fat": 0.5, "fib": 2.0, "sod": 110}
YOGURT_SIDE = {"kcal": 92, "pro": 5.3, "cho": 7.0, "fat": 4.5, "fib": 0.0, "sod": 70}


def _filter_templates(
    options: list[dict],
    c: dict,
    disliked_norm: list[str],
    fallback_template: dict,
) -> list[dict]:
    forbidden_kws = [normalize_search_text(k) for k in (c.get("forbidden_keywords") or []) if k]
    has_reflux = any(k in forbidden_kws for k in ("acili", "pul biber", "cikolata"))
    banned_terms = [k for k in set(disliked_norm + forbidden_kws) if k]

    valid = []
    for opt in options:
        if c.get("exclude_dairy") and opt.get("dairy"):
            continue
        if c.get("exclude_egg") and opt.get("egg"):
            continue
        if c.get("exclude_nuts") and opt.get("nuts"):
            continue
        if c.get("exclude_gluten") and opt.get("gluten"):
            continue
        if c.get("vegan_only") and not opt.get("vegan", not (opt.get("dairy") or opt.get("egg"))):
            continue
        if c.get("exclude_high_potassium") and opt.get("high_k"):
            continue
        if c.get("limit_vitamin_k") and opt.get("vit_k"):
            continue
        if has_reflux and opt.get("reflux"):
            continue
        ad_norm = normalize_search_text(opt.get("ad", ""))
        if any(term in ad_norm for term in banned_terms):
            continue
        valid.append(opt)
    return valid or [fallback_template]


PRIMARY_FOOD_GROUPS = [
    "tavuk", "hindi", "köfte", "kofte", "kıyma", "kiyma", "dana", "kuzu", "balık", "balik", "somon", "hamsi",
    "mercimek", "nohut", "fasulye", "börülce", "borulce", "barbunya", "humus",
    "kabak", "patlıcan", "patlican", "karnabahar", "brokoli", "ıspanak", "ispanak",
    "pırasa", "pirasa", "bamya", "enginar", "kereviz", "mantar", "lahana", "pazı", "pazi",
    "bulgur", "pilav", "makarna", "erişte", "eriste", "patates", "tarhana", "yumurta", "avokado",
]


def _dish_themes(title: str) -> set[str]:
    """Bir yemeğin ana malzemelerini/temasını çıkarır (aynı gün veya üst üste tekrarını önlemek için)."""
    t = title.lower()
    return {kw for kw in PRIMARY_FOOD_GROUPS if kw in t}


def _format_household_measure(tarif_adi: str, scale: float) -> str:
    """Ondalıklı porsiyon (0.75, 1.25 vb.) yerine hastanın anlayacağı Türk ev ölçüsüne çevirir."""
    t = tarif_adi.lower()

    # 1. Köfte yemekleri -> adet
    if "köfte" in t or "kofte" in t:
        adet = max(2, round(4 * scale))
        return f"{adet} adet (~{adet * 30} g)"

    # 2. Dolma / Karnıyarık / Mücver / Yumurta dolması -> adet
    if any(k in t for k in ("dolma", "karnıyarık", "karniyarik", "mücver", "mucver", "enginar", "biber")):
        if "dolma" in t or "karnıyarık" in t or "karniyarik" in t or "mücver" in t:
            adet = max(1, round(2 * scale))
            return f"{adet} adet"

    # 3. Parça et / tavuk / balık (ızgara, şiş, but, incik, fırın bütün tavuk) -> gram + köfte büyüklüğü
    if any(k in t for k in ("ızgara", "izgara", "şiş", "sis", "but", "incik", "bonfile", "biftek", "pirzola", "balık", "balik", "somon", "hamsi", "levrek", "çupra")) and not any(k in t for k in ("sebze", "kabak", "mercimek", "bulgur", "pilav", "güveç", "guvec", "sote", "türlü", "turlu")):
        grams = round((120 * scale) / 10) * 10
        kofte_es = max(2, round(grams / 30))
        return f"{grams} g (~{kofte_es} köfte büyüklüğünde)"

    # 4. Pilav / Bulgur / Makarna / Erişte -> yemek kaşığı (1 porsiyon = 6 yk)
    if any(k in t for k in ("pilav", "bulgur", "makarna", "erişte", "eriste")):
        yk = max(3, round(6 * scale))
        return f"{yk} yemek kaşığı"

    # 5. Varsayılan tencere / sebze / baklagil / tavuklu-etli yemek -> yemek kaşığı (1 porsiyon = 6-7 yk)
    yk = max(4, round(6 * scale))
    return f"{yk} yemek kaşığı"


def _cho_entry(cho_g: float, lif_g: float) -> dict:
    cho_r = round(max(0.0, cho_g), 1)
    lif_r = round(max(0.0, lif_g), 1)
    # Diyetisyenlik kuralı: Öğündeki posa >= 5 g ise yarısı/tamamı net CHO hesabında belirtilir
    net_cho = round(max(0.0, cho_r - lif_r), 1)
    return {
        "cho_g": cho_r,
        "lif_g": lif_r,
        "net_cho_g": net_cho,
        "cho_degisimi": round(cho_r / 15.0, 1),
    }


TR_CHO_REFERENCE_LIST = [
    {"besin": "1 ince dilim (25 g) tam buğday / çavdar ekmeği", "cho_g": 15, "degisim": 1.0},
    {"besin": "1 kase (200 ml) mercimek / tarhana / şehriye çorbası", "cho_g": 15, "degisim": 1.0},
    {"besin": "3 yemek kaşığı pişmiş bulgur / pirinç pilavı / makarna", "cho_g": 15, "degisim": 1.0},
    {"besin": "4 yemek kaşığı pişmiş kurubaklagil (mercimek, nohut, fasulye)", "cho_g": 15, "degisim": 1.0},
    {"besin": "1 orta boy meyve (elma, armut, portakal) veya 1 küçük muz", "cho_g": 15, "degisim": 1.0},
    {"besin": "1 su bardağı (200 ml) süt / yoğurt / kefir", "cho_g": 12, "degisim": 0.8},
    {"besin": "1 orta boy haşlanmış patates (90 g)", "cho_g": 15, "degisim": 1.0},
    {"besin": "3 yemek kaşığı (30 g) yulaf ezmesi", "cho_g": 18, "degisim": 1.2},
]


def optimize_weekly_menu(
    enerji_ve_makrolar: dict,
    constraints_dict: dict,
    ilac_etkilesimleri: list[dict],
    ranked_recipes: dict[str, list[dict]],
    gunluk_insulin_dozu: Optional[float] = None,
    sevmedigi_yemekler: Optional[list[str]] = None,
) -> tuple[list[dict], dict]:
    """
    Her gün için kalori, protein, karbonhidrat, sodyum hedeflerini ve ML tercih + sağlık skorlarını
    birlikte optimize eden 7 günlük tekrarsız Türk mutfağı menüsü üretir.
    """
    target_kcal = float(enerji_ve_makrolar["hedef_kalori_kcal"])
    makro = enerji_ve_makrolar["makrolar"]
    target_pro = float(makro["protein_g"])
    target_cho = float(makro["karbonhidrat_g"])
    target_fat = float(makro["yag_g"])
    max_sod = float(constraints_dict.get("max_sodium_mg") or 2300)

    disliked_norm = [normalize_search_text(x) for x in (sevmedigi_yemekler or []) if x and x.strip()]

    # İlaç zamanlama notları
    ilac_notlari = []
    for ilac in ilac_etkilesimleri:
        etiketler = ilac.get("etiketler", [])
        ad = ilac.get("girilen_ilac")
        if "take_empty_stomach" in etiketler:
            ilac_notlari.append(f"{ad}: Kahvaltıdan 30-60 dk önce aç karnına")
        if "take_with_food" in etiketler:
            ilac_notlari.append(f"{ad}: Öğünle birlikte (tok)")
        if "separate_dairy_calcium" in etiketler:
            ilac_notlari.append(f"{ad}: Süt/peynir ile 4 saat ara")
        if "separate_iron" in etiketler:
            ilac_notlari.append(f"{ad}: Demir ile ara bırak")

    ekmek_ad = "glütensiz/karabuğday ekmeği" if constraints_dict.get("exclude_gluten") else "tam buğday/çavdar ekmeği"
    yan_sut_ad = "1 kase yarım yağlı yoğurt / ayran"
    allow_yogurt = (
        not constraints_dict.get("exclude_dairy")
        and not constraints_dict.get("vegan_only")
        and not any(k in disliked_norm for k in ("yogurt", "ayran", "sut"))
    )

    breakfasts = _filter_templates(BREAKFAST_OPTIONS, constraints_dict, disliked_norm, SAFE_FALLBACK_BREAKFAST)
    snacks = _filter_templates(SNACK_OPTIONS, constraints_dict, disliked_norm, SAFE_FALLBACK_SNACK)

    # Sadece gerçekçi porsiyon kalorisi olan tarifleri al
    soups = [r for r in ranked_recipes.get("çorba", []) if 40 <= (r.get("est_kcal") or 0) <= 320]
    mains = [r for r in ranked_recipes.get("ana yemek", []) if 120 <= (r.get("est_kcal") or 0) <= 550]
    salads = [r for r in ranked_recipes.get("salata", []) if 30 <= (r.get("est_kcal") or 0) <= 280]

    # Fallback if overly strict (boş havuzda IndexError önlenir)
    soups = soups or ranked_recipes.get("çorba", [])[:10]
    mains = mains or ranked_recipes.get("ana yemek", [])[:20] or [SAFE_FALLBACK_MAIN]
    salads = salads or ranked_recipes.get("salata", [])[:10]

    used_mains: set[int] = set()
    used_soups: set[int] = set()
    used_salads: set[int] = set()
    used_breakfasts: dict[str, int] = {}
    used_snacks: dict[str, int] = {}
    last_breakfast_id: Optional[str] = None
    last_day_snack_ids: set[str] = set()
    last_day_main_themes: set[str] = set()

    rng = random.Random(42)
    weekly_plan = []
    daily_accuracies = []

    for day_idx, day_name in enumerate(DAYS_TR):
        avail_mains = [m for m in mains if m["recipe_id"] not in used_mains]
        if len(avail_mains) < 2:
            avail_mains = mains
        avail_soups = [s for s in soups if s["recipe_id"] not in used_soups] or soups
        avail_salads = [s for s in salads if s["recipe_id"] not in used_salads] or salads

        # Kahvaltı çeşitliliği: önce hiç kullanılmamışları, yoksa dün verilmeyen en az kullanılanları seç
        unused_bf = [b for b in breakfasts if used_breakfasts.get(b["id"], 0) == 0]
        if unused_bf:
            avail_bfs = unused_bf
        else:
            min_use = min(used_breakfasts.get(b["id"], 0) for b in breakfasts)
            avail_bfs = [
                b for b in breakfasts
                if used_breakfasts.get(b["id"], 0) == min_use and b["id"] != last_breakfast_id
            ] or [b for b in breakfasts if b["id"] != last_breakfast_id] or breakfasts
        # Humus haftada en fazla 1 gün
        non_humus = [b for b in avail_bfs if not (b["id"] == "bf_humus_vegan" and used_breakfasts.get("bf_humus_vegan", 0) >= 1)]
        avail_bfs = non_humus or avail_bfs

        # Ara öğün çeşitliliği: dün verilen ara öğünler bugün tekrar etmesin, kullanılmamışlar öncelikli olsun
        unused_sn = [s for s in snacks if used_snacks.get(s["id"], 0) == 0]
        if len(unused_sn) >= 2:
            avail_snacks = unused_sn
        else:
            not_yesterday = [s for s in snacks if s["id"] not in last_day_snack_ids]
            pool = not_yesterday if len(not_yesterday) >= 2 else snacks
            min_sn = min(used_snacks.get(s["id"], 0) for s in pool)
            avail_snacks = [s for s in pool if used_snacks.get(s["id"], 0) <= min_sn + 1] or pool

        best_combo = None
        best_loss = float("inf")

        # 500 aday kombinasyon üzerinde çok amaçlı optimizasyon (porsiyon + öğün + sodyum kontrolü)
        is_low_sod = max_sod <= 2000
        bread_choices = (
            [1, 2, 3] if target_kcal <= 1500
            else ([2, 3, 4, 5] if target_kcal <= 2050 else [4, 5, 6, 7])
        )
        portion_choices = (
            [0.75, 1.0] if target_kcal <= 1450
            else ([1.0, 1.25] if target_kcal <= 2050 else [1.0, 1.25, 1.5, 1.75])
        )
        allow_skip_sn2 = target_kcal <= 1450
        allow_skip_soup = target_kcal <= 1450

        n_trials = 500
        for _ in range(n_trials):
            bf = rng.choice(avail_bfs)
            sn1 = rng.choice(avail_snacks)
            sn2_pool = [x for x in avail_snacks if x["id"] != sn1["id"]] or avail_snacks
            sn2 = None if (allow_skip_sn2 and rng.random() < 0.5) else rng.choice(sn2_pool)
            sp = None if (allow_skip_soup and rng.random() < 0.4) else (rng.choice(avail_soups[:12]) if avail_soups else None)
            m_lunch = rng.choice(avail_mains[:16])
            m_dinner_pool = [x for x in avail_mains[:16] if x["recipe_id"] != m_lunch["recipe_id"]] or avail_mains
            m_dinner = rng.choice(m_dinner_pool)
            sal = rng.choice(avail_salads[:10]) if avail_salads else None

            p_lunch = rng.choice(portion_choices)
            p_dinner = rng.choice(portion_choices)
            bread_slices = rng.choice(bread_choices)
            include_yogurt = allow_yogurt and rng.choice([True, False])

            # Günlük toplam besin değerleri
            kcal = (
                bf["kcal"] + sn1["kcal"] + (sn2["kcal"] if sn2 else 0)
                + m_lunch["est_kcal"] * p_lunch + m_dinner["est_kcal"] * p_dinner
                + bread_slices * BREAD_SLICE["kcal"]
            )
            pro = (
                bf["pro"] + sn1["pro"] + (sn2["pro"] if sn2 else 0)
                + m_lunch["est_protein_g"] * p_lunch + m_dinner["est_protein_g"] * p_dinner
                + bread_slices * BREAD_SLICE["pro"]
            )
            cho = (
                bf["cho"] + sn1["cho"] + (sn2["cho"] if sn2 else 0)
                + m_lunch["est_carbs_g"] * p_lunch + m_dinner["est_carbs_g"] * p_dinner
                + bread_slices * BREAD_SLICE["cho"]
            )
            fat = (
                bf["fat"] + sn1["fat"] + (sn2["fat"] if sn2 else 0)
                + m_lunch["est_fat_g"] * p_lunch + m_dinner["est_fat_g"] * p_dinner
                + bread_slices * BREAD_SLICE["fat"]
            )
            fib = (
                bf["fib"] + sn1["fib"] + (sn2["fib"] if sn2 else 0)
                + m_lunch["est_fiber_g"] * p_lunch + m_dinner["est_fiber_g"] * p_dinner
                + bread_slices * BREAD_SLICE["fib"]
            )
            sod = (
                bf["sod"] + sn1["sod"] + (sn2["sod"] if sn2 else 0)
                + (m_lunch["est_sodium_mg"] * p_lunch + m_dinner["est_sodium_mg"] * p_dinner)
                + bread_slices * BREAD_SLICE["sod"]
            )

            if sp:
                kcal += sp["est_kcal"]
                pro += sp["est_protein_g"]
                cho += sp["est_carbs_g"]
                fat += sp["est_fat_g"]
                fib += sp["est_fiber_g"]
                sod += sp["est_sodium_mg"]
            if sal:
                kcal += sal["est_kcal"]
                pro += sal["est_protein_g"]
                cho += sal["est_carbs_g"]
                fat += sal["est_fat_g"]
                fib += sal["est_fiber_g"]
                sod += sal["est_sodium_mg"]
            if include_yogurt:
                kcal += YOGURT_SIDE["kcal"]
                pro += YOGURT_SIDE["pro"]
                cho += YOGURT_SIDE["cho"]
                fat += YOGURT_SIDE["fat"]
                sod += YOGURT_SIDE["sod"]

            # Çok amaçlı kayıp fonksiyonu (Kalori + Makro + Sodyum + Yemek Çeşitliliği - ML Benzerlik - Sağlık Skoru)
            kcal_err = abs(kcal - target_kcal) / max(1.0, target_kcal)
            pro_err = abs(pro - target_pro) / max(1.0, target_pro)
            cho_err = abs(cho - target_cho) / max(1.0, target_cho)
            fat_err = abs(fat - target_fat) / max(1.0, target_fat)
            sod_pen = max(0.0, (sod - max_sod) / max_sod) * (6.0 if is_low_sod else 4.5)

            # Aynı gün öğle-akşam-salata arasında ve dünkü ana yemeklerle aynı ana malzemenin üst üste gelmesini cezalandır
            l_themes = _dish_themes(m_lunch["tarif_adi"])
            d_themes = _dish_themes(m_dinner["tarif_adi"])
            s_themes = _dish_themes(sal["tarif_adi"]) if sal else set()
            same_day_overlap = len(l_themes & d_themes) + len((l_themes | d_themes) & s_themes)
            consec_day_overlap = len((l_themes | d_themes) & last_day_main_themes)
            variety_pen = (same_day_overlap * 1.2) + (consec_day_overlap * 0.6)

            ml_bonus = (m_lunch["ml_benzerlik_skoru"] + m_dinner["ml_benzerlik_skoru"]) * 0.25
            health_bonus = ((m_lunch["health_score"] + m_dinner["health_score"]) / 200.0) * 0.20

            loss = (
                (4.5 * kcal_err) + (1.3 * pro_err) + (1.0 * cho_err) + (0.8 * fat_err)
                + sod_pen + variety_pen - ml_bonus - health_bonus
            )

            if loss < best_loss:
                best_loss = loss
                best_combo = {
                    "bf": bf, "sn1": sn1, "sn2": sn2, "sp": sp,
                    "m_lunch": m_lunch, "m_dinner": m_dinner, "sal": sal,
                    "p_lunch": p_lunch, "p_dinner": p_dinner,
                    "bread_slices": bread_slices, "include_yogurt": include_yogurt,
                    "totals": {
                        "kcal": round(kcal),
                        "protein_g": round(pro, 1),
                        "karbonhidrat_g": round(cho, 1),
                        "yag_g": round(fat, 1),
                        "lif_g": round(fib, 1),
                        "sodyum_mg": round(sod),
                    },
                }

        # Seçilenleri kullanıldı olarak işaretle (7 gün çeşitlilik)
        used_mains.add(best_combo["m_lunch"]["recipe_id"])
        used_mains.add(best_combo["m_dinner"]["recipe_id"])
        bf_id = best_combo["bf"]["id"]
        used_breakfasts[bf_id] = used_breakfasts.get(bf_id, 0) + 1
        last_breakfast_id = bf_id
        sn1_id = best_combo["sn1"]["id"]
        used_snacks[sn1_id] = used_snacks.get(sn1_id, 0) + 1
        today_snacks = {sn1_id}
        if best_combo["sn2"]:
            sn2_id = best_combo["sn2"]["id"]
            used_snacks[sn2_id] = used_snacks.get(sn2_id, 0) + 1
            today_snacks.add(sn2_id)
        last_day_snack_ids = today_snacks
        last_day_main_themes = _dish_themes(best_combo["m_lunch"]["tarif_adi"]) | _dish_themes(best_combo["m_dinner"]["tarif_adi"])
        if best_combo["sp"]:
            used_soups.add(best_combo["sp"]["recipe_id"])
        if best_combo["sal"]:
            used_salads.add(best_combo["sal"]["recipe_id"])

        b_total = best_combo["bread_slices"]
        b_bf = max(1, b_total // 2)
        b_rest = max(0, b_total - b_bf)

        tot = best_combo["totals"]
        acc_pct = round(max(0.0, 100.0 - (abs(tot["kcal"] - target_kcal) / target_kcal) * 100.0), 1)
        daily_accuracies.append(acc_pct)

        p_l_str = _format_household_measure(best_combo["m_lunch"]["tarif_adi"], best_combo["p_lunch"])
        p_d_str = _format_household_measure(best_combo["m_dinner"]["tarif_adi"], best_combo["p_dinner"])
        tuz_notu = " (az tuzlu)" if is_low_sod else ""

        ogle_parts = []
        if best_combo["sp"]:
            ogle_parts.append(f"1 kase (2 kepçe) {best_combo['sp']['tarif_adi']} ({round(best_combo['sp']['est_kcal'])} kcal)")
        ogle_parts.append(f"{p_l_str} {best_combo['m_lunch']['tarif_adi']}{tuz_notu} ({round(best_combo['m_lunch']['est_kcal'] * best_combo['p_lunch'])} kcal)")
        if b_rest > 0:
            ogle_parts.append(f"{b_rest} ince dilim {ekmek_ad}")

        aksam_parts = [f"{p_d_str} {best_combo['m_dinner']['tarif_adi']}{tuz_notu} ({round(best_combo['m_dinner']['est_kcal'] * best_combo['p_dinner'])} kcal)"]
        if best_combo["sal"]:
            aksam_parts.append(f"1 kase (5 yemek kaşığı) {best_combo['sal']['tarif_adi']} ({round(best_combo['sal']['est_kcal'])} kcal)")
        if best_combo["include_yogurt"]:
            aksam_parts.append(yan_sut_ad)

        # Öğün bazlı Karbonhidrat Sayımı (15 g = 1 CHO değişimi)
        bf_cho = best_combo["bf"]["cho"] + b_bf * BREAD_SLICE["cho"]
        bf_fib = best_combo["bf"]["fib"] + b_bf * BREAD_SLICE["fib"]

        sn1_cho = best_combo["sn1"]["cho"]
        sn1_fib = best_combo["sn1"]["fib"]

        ogle_cho = (
            (best_combo["sp"]["est_carbs_g"] if best_combo["sp"] else 0.0)
            + best_combo["m_lunch"]["est_carbs_g"] * best_combo["p_lunch"]
            + b_rest * BREAD_SLICE["cho"]
        )
        ogle_fib = (
            (best_combo["sp"]["est_fiber_g"] if best_combo["sp"] else 0.0)
            + best_combo["m_lunch"]["est_fiber_g"] * best_combo["p_lunch"]
            + b_rest * BREAD_SLICE["fib"]
        )

        sn2_cho = best_combo["sn2"]["cho"] if best_combo["sn2"] else 0.0
        sn2_fib = best_combo["sn2"]["fib"] if best_combo["sn2"] else 0.0

        aksam_cho = (
            best_combo["m_dinner"]["est_carbs_g"] * best_combo["p_dinner"]
            + (best_combo["sal"]["est_carbs_g"] if best_combo["sal"] else 0.0)
            + (YOGURT_SIDE["cho"] if best_combo["include_yogurt"] else 0.0)
        )
        aksam_fib = (
            best_combo["m_dinner"]["est_fiber_g"] * best_combo["p_dinner"]
            + (best_combo["sal"]["est_fiber_g"] if best_combo["sal"] else 0.0)
        )

        ogun_cho = {
            "kahvalti": _cho_entry(bf_cho, bf_fib),
            "kusluk": _cho_entry(sn1_cho, sn1_fib),
            "ogle": _cho_entry(ogle_cho, ogle_fib),
            "ikindi": _cho_entry(sn2_cho, sn2_fib),
            "aksam": _cho_entry(aksam_cho, aksam_fib),
        }
        tot["cho_degisimi"] = round(tot["karbonhidrat_g"] / 15.0, 1)
        tot["net_cho_g"] = round(max(0.0, tot["karbonhidrat_g"] - tot["lif_g"]), 1)

        su_notu = f"Günlük {enerji_ve_makrolar['gunluk_su_ml']} ml su"
        ilac_ve_su = " | ".join(ilac_notlari + [su_notu])

        weekly_plan.append(
            {
                "gun": day_name,
                "kahvalti": f"{best_combo['bf']['ad']} + {b_bf} dilim {ekmek_ad}",
                "kusluk_ara_ogun": best_combo["sn1"]["ad"],
                "ogle": " + ".join(ogle_parts),
                "ikindi_ara_ogun": best_combo["sn2"]["ad"] if best_combo["sn2"] else "Şekersiz bitki çayı / maden suyu (opsiyonel)",
                "aksam": " + ".join(aksam_parts),
                "ogun_cho_sayimi": ogun_cho,
                "gunluk_toplam": tot,
                "kalori_uyum_yuzde": acc_pct,
                "ilac_ve_su_notu": ilac_ve_su,
            }
        )

    ic_ratio = round(500.0 / gunluk_insulin_dozu, 1) if (gunluk_insulin_dozu and gunluk_insulin_dozu > 0) else None
    meal_avg_cho = {}
    for meal_key in ("kahvalti", "kusluk", "ogle", "ikindi", "aksam"):
        avg_g = round(sum(d["ogun_cho_sayimi"][meal_key]["cho_g"] for d in weekly_plan) / len(weekly_plan), 1)
        avg_net = round(sum(d["ogun_cho_sayimi"][meal_key]["net_cho_g"] for d in weekly_plan) / len(weekly_plan), 1)
        entry = {
            "ort_cho_g": avg_g,
            "ort_net_cho_g": avg_net,
            "ort_cho_degisimi": round(avg_g / 15.0, 1),
        }
        if ic_ratio:
            entry["tahmini_bolus_unite"] = round(avg_g / ic_ratio, 1)
        meal_avg_cho[meal_key] = entry

    summary = {
        "ortalama_gunluk_kcal": round(sum(d["gunluk_toplam"]["kcal"] for d in weekly_plan) / len(weekly_plan)),
        "hedef_kalori_kcal": round(target_kcal),
        "ortalama_kalori_uyum_yuzde": round(sum(daily_accuracies) / len(daily_accuracies), 1),
        "ortalama_protein_g": round(sum(d["gunluk_toplam"]["protein_g"] for d in weekly_plan) / len(weekly_plan), 1),
        "ortalama_karbonhidrat_g": round(sum(d["gunluk_toplam"]["karbonhidrat_g"] for d in weekly_plan) / len(weekly_plan), 1),
        "ortalama_yag_g": round(sum(d["gunluk_toplam"]["yag_g"] for d in weekly_plan) / len(weekly_plan), 1),
        "ortalama_lif_g": round(sum(d["gunluk_toplam"]["lif_g"] for d in weekly_plan) / len(weekly_plan), 1),
        "ortalama_sodyum_mg": round(sum(d["gunluk_toplam"]["sodyum_mg"] for d in weekly_plan) / len(weekly_plan)),
        "karbonhidrat_sayimi": {
            "hedef_gunluk_cho_g": round(target_cho, 1),
            "hedef_gunluk_cho_degisimi": round(target_cho / 15.0, 1),
            "ortalama_gunluk_cho_degisimi": round(sum(d["gunluk_toplam"]["cho_degisimi"] for d in weekly_plan) / len(weekly_plan), 1),
            "ogun_ortalamalari": meal_avg_cho,
            "gunluk_insulin_dozu": gunluk_insulin_dozu,
            "insulin_cho_orani_500_kurali": ic_ratio,
            "referans_listesi": TR_CHO_REFERENCE_LIST,
        },
    }

    return weekly_plan, summary
