from pathlib import Path
from codecarbon import OfflineEmissionsTracker
import pandas as pd

klasor = Path(__file__).resolve().parent
if not (klasor / "flights.csv").exists():
    klasor = Path.home() / "Desktop" / "ucus_gecikme_tahmini"

olcum = OfflineEmissionsTracker(country_iso_code="TUR", project_name="veri_inceleme",
    output_dir=str(Path(__file__).resolve().parent), log_level="error")
olcum.start()
try:
    f = pd.read_csv(klasor / "flights.csv", parse_dates=["time_hour"])
    w = pd.read_csv(klasor / "weather.csv", parse_dates=["time_hour"])
    for ad, tablo in [("Ucus", f), ("Hava", w)]:
        print(ad, tablo.shape, "Tam tekrar", tablo.duplicated().sum())
        print(pd.DataFrame({"tip":tablo.dtypes, "eksik":tablo.isna().sum(),
                            "farkli":tablo.nunique()}))
    print(w.loc[:, "temp":"visib"].describe().T)
    print(w.nlargest(2,"wind_speed")[["origin","time_hour","wind_speed"]])
    print("Kalkis eksikleri farki", (f.dep_delay.isna()!=f.dep_time.isna()).sum())
    ucus = f[f.dep_delay.notna()].copy()
    ucus["gecikme"] = ucus.dep_delay >= 15
    print(ucus.dep_delay.describe())
    print(ucus.gecikme.value_counts())
    for grup in ["origin","month"]:
        print(ucus.groupby(grup).gecikme.agg(["size","sum","mean"]).round(4))
    # Saatlik olcumde ileriye bakmamak icin bir onceki saat kullanilir.
    ucus["onceki_saat"] = ucus.time_hour - pd.Timedelta(hours=1)
    birlesik = ucus.merge(w, left_on=["origin","onceki_saat"],
        right_on=["origin","time_hour"], how="left", validate="many_to_one", indicator=True)
    print(birlesik["_merge"].value_counts())
    print("Eksiksiz ana hava verisi",birlesik[["temp","humid","wind_speed","precip","visib"]].notna().all(axis=1).sum())
finally:
    print("Tahmini kg CO2e", olcum.stop())
