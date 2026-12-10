# Yapılacak İşler (Teknik & Klinik İyileştirme Listesi)

Bu dosya, projenin detaylı incelemesi sonucunda tespit edilen eksikler, hatalar, klinik güvenlik sızıntıları ve olmayan veriyi varmış gibi işleyen noktaların tamamını öncelik sırasına göre içerir.

---

## 1. Olmayan Bilgiyi Varmış Gibi Davranma & Sahte Varsayımlar (Yüksek Öncelik)

- [x] **Boş kan değerlerinde `None` basmayı ve sahte biyokimyasal kanıt üretmeyi düzelt** (`src/rules/clinical_rules.py`)
  - Kan değeri girilmeden sadece hastalık seçildiğinde `bulgu` metninde `None mg/dL`, `None/None mmHg` gibi ifadeler yerine yalnızca girilmiş değerleri göster; hiç ölçüm yoksa `"Tanı beyanına göre (biyokimyasal ölçüm girilmedi)"` yaz.
  - `generate_pes_diagnoses` fonksiyonunda ölçüm girilmemişse `"biyokimyasal bulgular (...) ile kanıtlanmıştır (S)"` yerine tıbbi tanı beyanına dayalı doğru PES cümlesi üret.
- [x] **Aktif hastaya "yetersiz fiziksel aktivite" tanısı koyma hatasını düzelt** (`src/rules/clinical_rules.py`)
  - `generate_pes_diagnoses` içinde BKİ ≥ 25 olan hastada `aktivite_duzeyi` `"aktif"` veya `"cok_aktif"` ise etiyolojide `"yetersiz fiziksel aktiviteye bağlı olarak"` yazma.
- [x] **ML Sınıflandırıcıda eksik kan değerlerini sahte normal değerlerle doldurmayı düzelt** (`src/ai/predictor.py`)
  - `_build_patient_features` içinde girilmeyen kan değerlerine sabit `120 / 185 / 95` atamak yerine eksik veri durumunu yönet (ör. eksik kan değeri varsa kullanıcıya/rapora *"eksik biyokimya nedeniyle sınırlı güven"* uyarısı ekle veya mevcut LDL/HbA1c/tanı bilgilerini tutarlı şekilde yansıt).
  - `_map_disease_to_en` tek hastalıkla sınırlı kalmasın; çoklu hastalıkları ve Böbrek/Gut/Çölyak/NAFLD/PKOS/Anemi/Hipotiroidi gibi durumları doğru ele al.
  - `food_aversions` alanını sabit `"None"` göndermek yerine hastanın gerçek tercih/kısıtlarıyla besle veya modelden temizle.
- [x] **Anlamsız tahmin üreten ML DASH Kısıt Regresyon modelini ($R^2 < 0$) düzelt veya kural tabanlı referansla değiştir** (`src/ai/train_models.py`, `src/ai/predictor.py`, `frontend/src/App.jsx`)
  - `min_daily_fiber_g` ($R^2 = -0.0083$), `min_daily_servings_of_vegetables` ($R^2 = -0.001$) ve `min_daily_servings_of_fruit` ($R^2 = -0.0116$) için ML tahmini sunmak yerine klinik kılavuz tabanlı (kalori/hastalık bazlı) gerçek hedefler kullan veya modeli anlamlı özelliklerle yeniden eğit.
  - Üst bardaki sabit `"● Model Aktif · %98.8"` etiketini `/api/metrics` endpoint'inden dinamik çek.
- [x] **Benzer Klinik Vaka (RAG) sorgusundaki sahte hastalık eklemeyi düzelt** (`src/ai/predictor.py`)
  - `retrieve_similar_cases` içindeki `"diabetes hypertension obesity anemia cholesterol" if patient.kan_degerleri.hba1c else ""` satırını kaldır; yalnızca hastada gerçekten yüksek/tanılı olan durumları sorguya ekle.
- [x] **Değişim Listesini vegan/vejetaryen ve alerjilere uyumlu hale getir** (`src/rules/calculator.py`)
  - `sut = 2` ve `et = max(2, ...)` sabitlerini kaldır; vegan veya süt/laktoz alerjili hastada süt/yoğurt değişimini 0 yapıp bitkisel/kurubaklagil/tofu alternatiflerine dağıt.
  - Değişim toplam kalorisi ile hedef kalori arasındaki sapmayı minimize et.
- [x] **Tarif besin değeri ve sodyum hesaplarını şeffaflaştır** (`src/preprocessing/enrich_recipes.py`, `src/ai/meal_optimizer.py`)
  - Eşleşmeyen malzemeleri sessizce `0` saymak yerine düşük kapsama oranına (`nutrition_coverage`) sahip tarifleri menü optimizasyonundan ele veya uyar.
  - `meal_optimizer.py` içindeki keyfi `sod_cook_factor` (`0.55` / `0.72`) çarpanını gözden geçir; gerçek sodyum değerini gizleme, düşük tuz uyarısı ver.

---

## 2. Kritik Klinik Güvenlik & Alerji / Kısıt Sızıntıları (Yüksek Öncelik)

- [x] **"Balık / Deniz Ürünleri" alerjisini backend ve filtreleme motoruna ekle** (`src/rules/models.py`, `src/rules/clinical_rules.py`, `src/rules/recipe_filter.py`, `src/ai/predictor.py`)
  - `FilterConstraints` içine `exclude_seafood: bool = False` ekle.
  - `clinical_rules.py` içinde `"balik"` / `"deniz"` alerjisinde `exclude_seafood = True` yap.
  - SQL sorgularında `has_seafood = 0` filtresini uygula.
- [x] **Kahvaltı ve Ara Öğün şablonlarındaki alerji/kısıt/sevmediği yemek sızıntılarını kapat** (`src/ai/meal_optimizer.py`)
  - `bf_bitkisel_yulaf` şablonunda badem sütü olduğu için `"nuts": True` olarak düzelt (veya badem sütünü çıkar).
  - Tüm `BREAKFAST_OPTIONS` ve `SNACK_OPTIONS` öğelerine `gluten` etiketi ekle (`bf_tost_ayran`, yulaflı seçenekler vb.) ve `exclude_gluten` kontrolünü `_filter_templates` içine ekle.
  - `_filter_templates` fonksiyonundaki tehlikeli `return valid or options[:1]` fallback'ini kaldır; alerjili hastaya asla yasaklı şablon döndürme (güvenli/nötr fallback oluştur).
  - `optimize_weekly_menu` fonksiyonuna `sevmedigi_yemekler` listesini geçir; kahvaltı, ara öğün ve akşam yan yoğurt seçimlerinde sevmediği malzemeleri filtrele.
  - Reflü/gastrit (domates, portakal) ve K vitamini kısıtı (yeşillik) için şablon filtrelemesi ekle.
  - Kullanılmayan `yan_sut_ad` laktozsuz yoğurt ölü kodunu temizle veya doğru şekilde bağla.
- [x] **Eksik hastalık kurallarını tamamla** (`src/rules/clinical_rules.py`)
  - Arayüzde seçilebilen `"Obezite"` ve `"Kalp-Damar Hastalığı"` için `clinical_rules.py` içinde klinik kurallar, kısıtlar (doymuş yağ, sodyum, lif vb.) ve bulgular ekle.
- [x] **Diyabet + Böbrek hastalığı makro çakışmasını çöz** (`src/rules/calculator.py`)
  - Hem Diyabet hem Böbrek hastası olan bir vakada Böbrek bloğunun `cho_pct = 55` yaparak Diyabetin `cho_pct = 45` kuralını ezmesini engelle (iki hastalık birlikteyken dengeli/kontrollü CHO + kontrollü protein formülü uygula).
- [x] **Hipertansiyon + Hiponatremi çakışmasını netleştir** (`src/rules/clinical_rules.py`)
  - Hiponatremi mevcutken sodyum kısıtlaması çelişkisini klinik uyarı ve kısıt seviyesinde tutarlı hale getir.
- [ ] **Veritabanı malzeme etiket listelerini genişlet ve yeniden üret** (`src/preprocessing/build_recipes.py`)
  - `high_potassium_risk` listesine `borulce`, `barbunya`, `domates`, `salca`, `pazi`, `kabak` vb. eksik yüksek potasyumlu besinleri ekle.
  - `has_gluten` listesine `cavdar`, `tarhana`, `soya sosu`, `yulaf` (çölyak kontaminasyon riski) ekle; glütensiz unlar (`misir unu`, `pirinc unu`, `karabugday unu`) için yanlış pozitif kontrolü yap.
  - Değişiklik sonrası `build_recipes.py`, `enrich_recipes.py` ve veritabanı güncellemesini çalıştır.

---

## 3. Kod Hataları (Bug'lar) ve Çökme Riskleri (Orta-Yüksek Öncelik)

- [ ] **Streamlit uygulamasındaki (`app.py`) çökme hatasını ve eksik alanları düzelt** (`app.py`)
  - `menu_df` oluştururken yalnızca gösterilecek sütunları seç (10 sütuna 7 başlık atama `ValueError` hatasını gider).
  - Yeni eklenen kan değerlerini (`sodyum`, `ure`, `egfr`, `pt_inr`, `tsh`, `hdl`) ve `gunluk_insulin_dozu` alanını Streamlit arayüzüne ekle.
- [x] **Boş ana yemek havuzunda `IndexError` çökmesini önle** (`src/ai/meal_optimizer.py`)
  - `avail_mains` boş kaldığında `rng.choice(avail_mains[:16])` çökmesi yerine anlamlı bir hata/uyarı veya güvenli alternatif döndür.
- [x] **İlaç notu varken günlük su hedefinin kaybolmasını düzelt** (`src/ai/meal_optimizer.py`)
  - `ilac_ve_su_notu` alanında hem ilaç zamanlama notlarını hem de günlük su hedefini (`gunluk_su_ml`) her zaman birlikte göster.
- [ ] **Frontend kan değeri validasyonunu ve eksik alanları düzelt** (`frontend/src/App.jsx`)
  - Kan değeri ve insülin kutularına geçersiz/sayı dışı metin girildiğinde sessizce `null` göndermek yerine kullanıcıya doğrulama uyarısı göster.
  - `PRESETS` objelerindeki `kan` sözlüklerine eksik alanları (`sodyum`, `ure`, `pt_inr`, `hdl`) ekle.
  - `hdl` alanını frontend `BLOOD_FIELDS` listesine ve `clinical_rules.py` lipid profili değerlendirmesine (düşük HDL uyarısı) ekle.

---

## 4. Performans, Mimari ve İyileştirmeler (Orta-Düşük Öncelik)

- [ ] **Gereksiz çift SQLite tarif sorgusunu kaldır** (`src/ai/predictor.py`, `src/rules/engine.py`)
  - `build_full_plan` içinde `analyze_patient` çağrılırken kullanılmayan `filter_safe_recipes` sorgusunu atla (parametreyle kapatılabilir yap), yalnızca `rank_safe_recipes_ml` çalışsın.
- [ ] **İlaç eşleştirme ve ARB grubu notlarını güçlendir** (`src/rules/drug_checker.py`)
  - Kısmi `LIKE '%...%'` eşleşmesinde minimum uzunluk (örn. ≥ 4 karakter) ve kelime sınırı kontrolü ekleyerek yanlış ilaç eşleşmesini önle.
  - `CLINICAL_DRUG_MICRONUTRIENT_NOTES` içine ARB grubu ilaçları (`losartan`, `valsartan`, `candesartan`, `irbesartan`, `telmisartan`, `olmesartan`) için potasyum uyarısı ekle.
- [ ] **CORS yapılandırmasını düzelt** (`api/main.py`)
  - `allow_origins=["*"]` ile birlikte `allow_credentials=False` yap (veya canlı ortamda belirli origin listesi tanımla).
- [ ] **API'den dönen ama arayüzde kullanılmayan alanları değerlendir** (`frontend/src/App.jsx`, `src/ai/predictor.py`)
  - `benzer_klinik_vakalar` (RAG) ve `ml_onerilen_tarifler` alanlarını ya arayüzde/raporda anlamlı şekilde göster ya da gereksiz hesaplama maliyetini azaltmak için kaldır.
- [ ] **Otomatik test kapsamını genişlet** (`src/ai/evaluate.py` veya yeni test dosyası)
  - Boş kan değerleri, tüm alerjiler (özellikle Balık, Gluten, Kuruyemiş, Laktoz), vegan/vejetaryen, sevmediği yemekler ve çoklu hastalık kombinasyonları için regresyon testleri ekle.
