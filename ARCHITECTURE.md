# Diyetisyen Yapay Zeka Asistanı — Sistem Mimarisi (v2)

## 1. Genel Mimari (Hibrit Klinik + Kendi Eğittiğimiz ML)

Klinik beslenmede halüsinasyonu önlemek ve Türkiye'deki Beslenme ve Diyetetik ödev standartlarına (ADIME/PES tanısı, kan değerleri, ilaç–besin etkileşimleri, değişim listeleri, kalori/makro uyumu) tam uyum sağlamak için sistem **3 katmanlı, %100 yerel hibrit yapay zeka** olarak tasarlanmıştır:

```text
[Hasta Girdisi: Antropometri + 18 Kan Değeri + İlaçlar + Alerji + Sevdiği/Sevmediği Yemekler]
                                        │
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 1: Veri & Bilgi Tabanı (data/diyetisyen.db + data/processed/)         │
│ • USDA Foundation Foods (498) & Daily Nutrition (587)                        │
│ • 3.319 Türkçe Yemek Tarifi (%97.89 malzeme besin kapsamı, porsiyon kcal/    │
│   makro/sodyum/potasyum, yüksek GI, hamur işi/kızartma & sağlık skoru 0-100) │
│ • 1.423 İlaç–Besin Etkileşimi (DrugBank 6.0 + 105+ Türk ticari marka eşleme) │
│ • 6.000 Klinik Hasta, 150 Klinik Vaka, 10.000 DASH Kısıt Profili             │
└──────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 2: Deterministik Klinik Kural Motoru (src/rules/)                     │
│ • BKİ, İdeal & Düzeltilmiş Ağırlık, BMH (Mifflin-St Jeor), TDEE              │
│ • Türkiye Değişim Listesi (Süt, Et, EYG, Sebze, Meyve, Yağ)                  │
│ • 18 Kan Parametresi + Diyabet/HT/KBH/Gut/NAFLD/PKOS/Hipotiroidi/Reflü       │
│ • İlaç–Besin & İlaç–Mikro Besin Çapraz Kontrolü + Otomatik ADIME/PES Tanısı  │
└──────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 3: Kendi Eğittiğimiz Yapay Zeka & Optimizasyon Motoru (src/ai/)       │
│ • Model 1: Klinik Diyet Stratejisi Sınıflandırıcısı (5-Fold CV RandomForest) │
│ • Model 2: Klinik DASH Besin Kısıtı Regresyon Modeli (10.000 profil)         │
│ • Model 3: Türkçe Tarif Benzerlik & Öneri Modeli (TF-IDF Cosine Similarity)  │
│ • Model 4: Klinik Vaka RAG Benzerlik Modeli (150 vaka)                       │
│ • Çok Amaçlı 7 Günlük Menü Optimizasyon Algoritması + ADIME Ödev Raporu      │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 2. Çalıştırma Komutları

```bash
# 1. Veri önişleme + tarif besin değeri zenginleştirme
python3 -m src.preprocessing.run_all
python3 -m src.preprocessing.enrich_recipes

# 2. Tüm ML modellerini 5-Fold CV ile eğitme
python3 -m src.ai.train_models

# 3. 5 zorlu klinik vaka üzerinde otomatik değerlendirme
python3 -m src.ai.evaluate

# 4. Örnek vaka için ADIME ödev raporu üretme
python3 -m src.ai.predictor
```
