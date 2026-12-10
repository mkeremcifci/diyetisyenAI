from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class BloodValues:
    aclik_glukoz: Optional[float] = None       # mg/dL
    hba1c: Optional[float] = None              # %
    total_kolesterol: Optional[float] = None   # mg/dL
    ldl: Optional[float] = None                # mg/dL
    hdl: Optional[float] = None                # mg/dL
    trigliserid: Optional[float] = None        # mg/dL
    tansiyon_sistolik: Optional[float] = None  # mmHg
    tansiyon_diyastolik: Optional[float] = None
    potasyum: Optional[float] = None           # mEq/L
    sodyum: Optional[float] = None             # mEq/L
    urik_asit: Optional[float] = None          # mg/dL
    ferritin: Optional[float] = None           # ng/mL
    hemoglobin: Optional[float] = None         # g/dL
    b12: Optional[float] = None                # pg/mL
    d_vitamini: Optional[float] = None         # ng/mL
    kreatinin: Optional[float] = None          # mg/dL
    egfr: Optional[float] = None               # mL/min/1.73m2
    ure: Optional[float] = None                # mg/dL
    pt_inr: Optional[float] = None             # INR
    tsh: Optional[float] = None                # mIU/L


@dataclass
class PatientProfile:
    ad_soyad: str
    yas: int
    cinsiyet: str  # "kadin" veya "erkek"
    boy_cm: float
    kilo_kg: float
    aktivite_duzeyi: str = "sedanter"  # sedanter, hafif, orta, aktif, cok_aktif
    hedef: str = "koruma"              # kilo_verme, koruma, kilo_alma
    hastaliklar: list[str] = field(default_factory=list)
    ilaclar: list[str] = field(default_factory=list)
    kan_degerleri: BloodValues = field(default_factory=BloodValues)
    alerjiler: list[str] = field(default_factory=list)
    sevdigi_yemekler: list[str] = field(default_factory=list)
    sevmedigi_yemekler: list[str] = field(default_factory=list)
    diyet_tercihi: str = "normal"      # normal, vejetaryen, vegan
    gunluk_insulin_dozu: Optional[float] = None  # Ünite/gün (opsiyonel, 500 kuralı I:C hesabı için)


@dataclass
class FilterConstraints:
    exclude_gluten: bool = False
    exclude_dairy: bool = False
    exclude_nuts: bool = False
    exclude_egg: bool = False
    exclude_seafood: bool = False
    exclude_added_sugar: bool = False
    exclude_high_gi: bool = False
    exclude_pastry_fried: bool = True
    exclude_high_potassium: bool = False
    exclude_high_purine: bool = False
    limit_vitamin_k: bool = False
    vegetarian_only: bool = False
    vegan_only: bool = False
    min_health_score: float = 55.0
    max_sodium_mg: Optional[int] = None
    max_portion_sodium_mg: Optional[float] = None
    max_portion_sat_fat_g: Optional[float] = None
    min_fiber_g: int = 25
    forbidden_keywords: list[str] = field(default_factory=list)


@dataclass
class ClinicalAssessment:
    hasta_ozeti: dict
    enerji_ve_makrolar: dict
    degisim_listesi: dict
    klinik_bulgular: list[dict]
    ilac_etkilesimleri: list[dict]
    kisitlar: dict
    uygun_tarif_havuzu: dict

    def to_dict(self) -> dict:
        return asdict(self)
