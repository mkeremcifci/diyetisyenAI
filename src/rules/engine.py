import json
from dataclasses import asdict
from src.rules.models import PatientProfile, BloodValues, FilterConstraints, ClinicalAssessment
from src.rules.calculator import calculate_energy_and_macros
from src.rules.clinical_rules import evaluate_clinical_rules
from src.rules.drug_checker import check_drug_interactions
from src.rules.recipe_filter import filter_safe_recipes


def analyze_patient(
    patient: PatientProfile,
    recipes_per_category: int = 8,
    include_recipes: bool = True,
) -> ClinicalAssessment:
    constraints = FilterConstraints()

    enerji_ve_makrolar, degisim_listesi = calculate_energy_and_macros(patient)
    klinik_bulgular = evaluate_clinical_rules(patient, constraints)
    ilac_etkilesimleri = check_drug_interactions(patient.ilaclar, constraints)
    uygun_tarif_havuzu = (
        filter_safe_recipes(patient, constraints, per_category_limit=recipes_per_category)
        if include_recipes
        else {}
    )

    hasta_ozeti = {
        "ad_soyad": patient.ad_soyad,
        "yas": patient.yas,
        "cinsiyet": patient.cinsiyet,
        "boy_cm": patient.boy_cm,
        "kilo_kg": patient.kilo_kg,
        "hedef": patient.hedef,
        "hastaliklar": patient.hastaliklar,
        "ilaclar": patient.ilaclar,
        "alerjiler": patient.alerjiler,
        "sevdigi_yemekler": patient.sevdigi_yemekler,
        "sevmedigi_yemekler": patient.sevmedigi_yemekler,
    }

    return ClinicalAssessment(
        hasta_ozeti=hasta_ozeti,
        enerji_ve_makrolar=enerji_ve_makrolar,
        degisim_listesi=degisim_listesi,
        klinik_bulgular=klinik_bulgular,
        ilac_etkilesimleri=ilac_etkilesimleri,
        kisitlar=asdict(constraints),
        uygun_tarif_havuzu=uygun_tarif_havuzu,
    )


if __name__ == "__main__":
    # Örnek diyetisyenlik ödev vakası testi
    demo_patient = PatientProfile(
        ad_soyad="Ayşe Yılmaz (Örnek Vaka)",
        yas=54,
        cinsiyet="kadin",
        boy_cm=162,
        kilo_kg=84,
        aktivite_duzeyi="hafif",
        hedef="kilo_verme",
        hastaliklar=["Tip 2 Diyabet", "Hipertansiyon"],
        ilaclar=["Glucophage", "Coumadin", "Euthyrox"],
        kan_degerleri=BloodValues(
            aclik_glukoz=148,
            hba1c=7.4,
            ldl=155,
            trigliserid=195,
            tansiyon_sistolik=145,
            tansiyon_diyastolik=92,
            ferritin=14,
            d_vitamini=16,
        ),
        alerjiler=[],
        sevdigi_yemekler=["tavuk", "mercimek", "kabak", "yoğurt"],
        sevmedigi_yemekler=["patlıcan", "pırasa", "balık"],
    )

    result = analyze_patient(demo_patient, recipes_per_category=5)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
