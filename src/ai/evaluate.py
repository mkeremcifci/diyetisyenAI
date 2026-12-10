from src.rules.models import PatientProfile, BloodValues
from src.ai.predictor import DietAI
from src.preprocessing.text_utils import normalize_search_text


TEST_CASES = [
    PatientProfile(
        ad_soyad="Vaka 1: Tip 2 Diyabet + HT + Obezite",
        yas=54, cinsiyet="kadin", boy_cm=162, kilo_kg=84,
        aktivite_duzeyi="hafif", hedef="kilo_verme",
        hastaliklar=["Tip 2 Diyabet", "Hipertansiyon"],
        ilaclar=["Glucophage", "Coumadin", "Euthyrox"],
        kan_degerleri=BloodValues(aclik_glukoz=148, hba1c=7.4, ldl=155, trigliserid=195, tansiyon_sistolik=145, tansiyon_diyastolik=92, ferritin=14, d_vitamini=16),
        sevdigi_yemekler=["tavuk", "mercimek", "kabak", "yoğurt"],
        sevmedigi_yemekler=["patlıcan", "pırasa", "balık"],
    ),
    PatientProfile(
        ad_soyad="Vaka 2: Kronik Böbrek (Evre 3) + Hiperkalemi",
        yas=63, cinsiyet="erkek", boy_cm=174, kilo_kg=78,
        aktivite_duzeyi="sedanter", hedef="koruma",
        hastaliklar=["Kronik Böbrek Hastalığı", "Hipertansiyon"],
        ilaclar=["Delix", "Lasix"],
        kan_degerleri=BloodValues(potasyum=5.4, kreatinin=1.8, egfr=42, tansiyon_sistolik=148, tansiyon_diyastolik=88),
        sevdigi_yemekler=["tavuk", "kabak", "elma", "pilav"],
        sevmedigi_yemekler=["bamya", "kereviz"],
    ),
    PatientProfile(
        ad_soyad="Vaka 3: Gut + Hiperlipidemi",
        yas=48, cinsiyet="erkek", boy_cm=178, kilo_kg=95,
        aktivite_duzeyi="orta", hedef="kilo_verme",
        hastaliklar=["Gut", "Hiperlipidemi"],
        ilaclar=["Lipitor", "Allopurinol"],
        kan_degerleri=BloodValues(urik_asit=8.4, ldl=178, total_kolesterol=255, trigliserid=240),
        sevdigi_yemekler=["tavuk", "yoğurt", "sebze", "salata"],
        sevmedigi_yemekler=["brokoli", "karnabahar"],
    ),
    PatientProfile(
        ad_soyad="Vaka 4: Çölyak + Demir Eksikliği + Hipotiroidi",
        yas=29, cinsiyet="kadin", boy_cm=166, kilo_kg=56,
        aktivite_duzeyi="orta", hedef="koruma",
        hastaliklar=["Çölyak", "Hipotiroidi", "Anemi"],
        ilaclar=["Euthyrox", "Ferro Sanol"],
        kan_degerleri=BloodValues(ferritin=9, hemoglobin=10.8, tsh=6.1, b12=190, d_vitamini=14),
        alerjiler=["gluten"],
        sevdigi_yemekler=["köfte", "mercimek", "yumurta", "kabak"],
        sevmedigi_yemekler=["mantar"],
    ),
    PatientProfile(
        ad_soyad="Vaka 5: PKOS + NAFLD + Laktoz İntoleransı (Vejetaryen)",
        yas=26, cinsiyet="kadin", boy_cm=164, kilo_kg=76,
        aktivite_duzeyi="hafif", hedef="kilo_verme",
        hastaliklar=["PKOS", "Karaciğer Yağlanması"],
        ilaclar=["Glucophage"],
        kan_degerleri=BloodValues(aclik_glukoz=112, hba1c=6.0, trigliserid=175, d_vitamini=18),
        alerjiler=["laktoz"],
        diyet_tercihi="vejetaryen",
        sevdigi_yemekler=["mercimek", "nohut", "kabak", "salata"],
        sevmedigi_yemekler=["soğan"],
    ),
]


def evaluate_all() -> None:
    ai = DietAI()
    print("=== 5 FARKLI KLİNİK DİYETİSYENLİK VAKASI DEĞERLENDİRMESİ ===\n")
    total_scores = []

    for case in TEST_CASES:
        plan = ai.build_full_plan(case)
        opt = plan["menu_optimizasyon_ozeti"]
        menu = plan["haftalik_menu"]

        # 1. Kalori uyumu (max 30 puan)
        cal_acc = opt["ortalama_kalori_uyum_yuzde"]
        cal_score = 30.0 * min(1.0, cal_acc / 95.0)

        # 2. Sevmediği yemek sızıntı kontrolü (max 25 puan)
        disliked_norm = [normalize_search_text(x) for x in case.sevmedigi_yemekler if x]
        leaks = []
        for g in menu:
            day_text = normalize_search_text(f"{g['kahvalti']} {g['ogle']} {g['aksam']}")
            for d in disliked_norm:
                if d in day_text:
                    leaks.append((g["gun"], d))
        safety_score = 25.0 if not leaks else max(0.0, 25.0 - len(leaks) * 8.0)

        # 3. İlaç eşleşme & PES tanısı (max 25 puan)
        matched_drugs = sum(1 for x in plan["ilac_etkilesimleri"] if x["bulundu"])
        drug_ratio = matched_drugs / max(1, len(case.ilaclar))
        pes_ok = 1.0 if len(plan["pes_tanilari"]) >= 1 else 0.0
        clinical_score = 15.0 * drug_ratio + 10.0 * pes_ok

        # 4. Sodyum & Çeşitlilik (max 20 puan)
        max_sod = plan["kisitlar"].get("max_sodium_mg") or 2300
        sod_ok = 10.0 if opt["ortalama_sodyum_mg"] <= max_sod * 1.05 else 5.0
        unique_lunches = len(set(g["ogle"] for g in menu))
        div_score = 10.0 * (unique_lunches / 7.0)

        case_total = round(cal_score + safety_score + clinical_score + sod_ok + div_score, 1)
        total_scores.append(case_total)

        print(f"📌 {case.ad_soyad}")
        print(f"   Puan: {case_total}/100 | Kalori: {opt['ortalama_gunluk_kcal']}/{opt['hedef_kalori_kcal']} kcal (%{cal_acc} uyum)")
        print(f"   Makro Ort: PRO={opt['ortalama_protein_g']}g, CHO={opt['ortalama_karbonhidrat_g']}g, YAĞ={opt['ortalama_yag_g']}g, Lif={opt['ortalama_lif_g']}g, Na={opt['ortalama_sodyum_mg']}mg")
        print(f"   İlaç Eşleşme: {matched_drugs}/{len(case.ilaclar)} | PES Tanısı: {len(plan['pes_tanilari'])} | Sızıntı: {len(leaks)} | Farklı Öğle: {unique_lunches}/7")
        print(f"   Örnek Pazartesi Öğle : {menu[0]['ogle']}")
        print(f"   Örnek Pazartesi Akşam: {menu[0]['aksam']}\n")

    print(f"=== GENEL ORTALAMA KLİNİK KALİTE PUANI: {sum(total_scores)/len(total_scores):.1f} / 100 ===\n")
    run_regression_checks(ai)


def run_regression_checks(ai: DietAI) -> None:
    """Eksik veri, alerji sızıntısı, çakışan hastalık ve ilaç güvenliği regresyon testleri."""
    print("=== KLİNİK GÜVENLİK & REGRESYON TESTLERİ ===")

    # 1. Boş kan değeri + aktif hasta: None yok, sahte "yetersiz aktivite" yok
    p1 = PatientProfile(
        ad_soyad="Regresyon 1", yas=42, cinsiyet="erkek", boy_cm=175, kilo_kg=86,
        aktivite_duzeyi="cok_aktif", hedef="kilo_verme",
        hastaliklar=["Tip 2 Diyabet", "Hipertansiyon", "Kalp-Damar Hastalığı", "Obezite"],
    )
    r1 = ai.build_full_plan(p1)
    for b in r1["klinik_bulgular"]:
        assert "None" not in b["bulgu"], f"None bulundu: {b}"
    for pes in r1["pes_tanilari"]:
        assert "None" not in pes and "yetersiz fiziksel aktivite" not in pes, pes
    assert r1["ml_tahmini"]["guven_notu"] is not None

    # 2. Balık alerjisi: exclude_seafood=True ve menüde balık yok
    p2 = PatientProfile(
        ad_soyad="Regresyon 2", yas=35, cinsiyet="kadin", boy_cm=165, kilo_kg=62,
        alerjiler=["Balık / Deniz Ürünleri"],
    )
    r2 = ai.build_full_plan(p2)
    assert r2["kisitlar"]["exclude_seafood"] is True
    for g in r2["haftalik_menu"]:
        txt = normalize_search_text(f"{g['kahvalti']} {g['ogle']} {g['aksam']}")
        for w in ("balik", "somon", "hamsi", "levrek", "cupra"):
            assert w not in txt, f"Balık sızıntısı: {w}"

    # 3. Çoklu kısıtlı vegan (Gluten + Laktoz + Kuruyemiş + Yumurta + Balık + K+ + INR)
    p3 = PatientProfile(
        ad_soyad="Regresyon 3", yas=40, cinsiyet="kadin", boy_cm=165, kilo_kg=65,
        diyet_tercihi="vegan",
        alerjiler=["Gluten", "Laktoz / Süt Ürünleri", "Kuruyemiş / Fıstık", "Yumurta", "Balık / Deniz Ürünleri"],
        hastaliklar=["Kronik Böbrek Hastalığı", "Tip 2 Diyabet"],
        kan_degerleri=BloodValues(potasyum=5.5, pt_inr=2.4),
        sevmedigi_yemekler=["domates", "elma"],
    )
    r3 = ai.build_full_plan(p3)
    assert r3["degisim_listesi"]["sut_yogurt"] == 0 and r3["degisim_listesi"]["et_yumurta_peynir"] == 0
    assert r3["enerji_ve_makrolar"]["makrolar"]["karbonhidrat_yuzde"] == 48
    for g in r3["haftalik_menu"]:
        bf_sn = normalize_search_text(f"{g['kahvalti']} {g['kusluk_ara_ogun']}")
        for bad in ("badem", "yulaf", "yumurta", "peynir", "tost", "ceviz", "fistik", "elma", "domates", "yogurt"):
            assert bad not in bf_sn, f"Çoklu kısıt sızıntısı: {bad} in {bf_sn}"

    # 4. Normal HbA1c RAG sahte vaka üretmemeli + ARB ilaç potasyum notu + su notu kaybolmamalı
    p4 = PatientProfile(
        ad_soyad="Regresyon 4", yas=50, cinsiyet="kadin", boy_cm=165, kilo_kg=65,
        ilaclar=["Cozaar"],
        kan_degerleri=BloodValues(hba1c=5.1, hdl=42, sodyum=132),
    )
    r4 = ai.build_full_plan(p4)
    assert r4["kisitlar"]["max_sodium_mg"] is None
    assert any("ARB" in u for ilac in r4["ilac_etkilesimleri"] for u in ilac["turkce_uyarilar"])
    assert "ml su" in r4["haftalik_menu"][0]["ilac_ve_su_notu"]
    assert ai.retrieve_similar_cases(
        PatientProfile(ad_soyad="OnlyNormalHbA1c", yas=30, cinsiyet="kadin", boy_cm=165, kilo_kg=60, kan_degerleri=BloodValues(hba1c=5.1))
    ) == []

    print("✅ Tüm 4 regresyon güvenlik grubu başarıyla geçti!")


if __name__ == "__main__":
    evaluate_all()
