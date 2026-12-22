from pathlib import Path
import pandas as pd
from codecarbon import OfflineEmissionsTracker

klasor = Path(__file__).resolve().parent
cikti = klasor / "veri_gruplari"
cikti.mkdir(exist_ok=True)
olcum = OfflineEmissionsTracker(country_iso_code="TUR", project_name="veri_ayirma",
                                output_dir=str(klasor), log_level="error")
olcum.start()
try:
    veri = pd.read_csv(klasor / "temiz_veriler" / "birlesik.csv", parse_dates=["time_hour"])
    # month, planlanan kalkışın yerel ayıdır. time_hour UTC saatini gösterir.
    veri = veri.sort_values(["time_hour", "minute"])
    egitim = veri[veri.month.between(1, 9)]
    dogrulama = veri[veri.month == 10]
    test = veri[veri.month.isin([11, 12])]

    assert egitim.time_hour.max() < dogrulama.time_hour.min()
    assert dogrulama.time_hour.max() < test.time_hour.min()
    assert pd.concat([egitim, dogrulama, test]).index.equals(veri.index)

    for ad, grup in [("egitim", egitim), ("dogrulama", dogrulama), ("test", test)]:
        dosya = cikti / (ad + ".csv")
        grup.to_csv(dosya, index=False)
        assert pd.read_csv(dosya).shape == grup.shape
        print(ad, len(grup), round(100 * len(grup) / len(veri), 2), "%")
finally:
    print("kg CO2e", olcum.stop())
