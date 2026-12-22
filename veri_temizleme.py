from pathlib import Path
import pandas as pd
from codecarbon import OfflineEmissionsTracker

klasor = Path(__file__).resolve().parent
sonuc = klasor / "temiz_veriler"
sonuc.mkdir(exist_ok=True)
olcum = OfflineEmissionsTracker(country_iso_code="TUR", project_name="veri_temizleme",
                                output_dir=str(klasor), log_level="error")
olcum.start()
try:
    f = pd.read_csv(klasor / "flights.csv", parse_dates=["time_hour"])
    w = pd.read_csv(klasor / "weather.csv", parse_dates=["time_hour"])

    # Bilinmeyen gecikmeleri 0 olarak etiketlemiyoruz.
    u = f.dropna(subset=["dep_delay"]).copy()
    u["gecikme"] = (u["dep_delay"] >= 15).astype(int)
    print("Hedefi eksik:", len(f)-len(u))
    print(u.gecikme.value_counts())

    # Yalnızca uçuş öncesi bilinen girdileri, eşleştirme zamanını ve hedefi tut.
    u = u[["time_hour","month","day","hour","minute","origin","dest",
           "carrier","distance","gecikme"]].copy()
    # Sadece daha önce saptanan şüpheli ölçümü boş bırak.
    maske = ((w.origin == "EWR") & (w.time_hour == "2013-02-12 08:00:00")
             & (w.wind_speed > 1000))
    print("Supheli olcum:", maske.sum())
    w.loc[maske, "wind_speed"] = float("nan")
    w = w.drop(columns=["wind_gust"])
    print("Eksik ruzgar hizi:", w.wind_speed.isna().sum())
    # Eksik hava değerlerini eğitim/test ayrımından sonra dolduracağız.
    assert not w.duplicated(["origin","time_hour"]).any()
    assert len(u) == f.dep_delay.notna().sum()
    assert u.gecikme.sum() == (f.dep_delay >= 15).sum()
    for ad, tablo in [("ucuslar",u),("hava",w)]:
        dosya = sonuc / (ad + ".csv")
        tablo.to_csv(dosya,index=False)
        assert pd.read_csv(dosya).shape == tablo.shape
        print(ad,tablo.shape)
finally:
    print("kg CO2e",olcum.stop())
