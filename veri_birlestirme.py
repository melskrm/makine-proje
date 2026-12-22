from pathlib import Path
import pandas as pd
from codecarbon import OfflineEmissionsTracker

ev = Path(__file__).resolve().parent
d = ev / "temiz_veriler"
takip = OfflineEmissionsTracker(country_iso_code="TUR", project_name="eslestirme",
    output_dir=str(ev), log_level="error")

def eslestir(tablo, hava):
    # Her uçuş için aynı havalimanındaki önceki saat dilimini seç.
    tablo = tablo.copy()
    tablo["hava_saati"] = tablo.time_hour - pd.Timedelta(hours=1)
    return tablo.merge(hava, on=["origin","hava_saati"], how="left",
                       validate="many_to_one", indicator=True)

takip.start()
try:
    ham = pd.read_csv(ev / "flights.csv", parse_dates=["time_hour"])
    u = pd.read_csv(d / "ucuslar.csv", parse_dates=["time_hour"])
    w = pd.read_csv(d / "hava.csv", parse_dates=["time_hour"])
    alanlar = ["temp","humid","wind_speed","precip","visib","pressure","wind_dir","dewp"]
    hava = w[["origin","time_hour"]+alanlar].rename(columns={"time_hour":"hava_saati"})

    # Eksiklik oranının paydası tüm planlı uçuşlar olmalı.
    tum = eslestir(ham[["origin","time_hour","month","dep_delay"]],hava)
    tum["eksik"] = tum.dep_delay.isna()
    tum["yagis"] = (tum.precip.gt(0).map({True:"var",False:"yok"})
                    .where(tum.precip.notna(),"bilinmiyor"))
    rapor = []
    for alan in ["month","origin","yagis"]:
        g = tum.groupby(alan).eksik.agg(["size","sum","mean"])
        g.columns = ["toplam","eksik","yuzde"]
        g["yuzde"] = (100*g.yuzde).round(3)
        print(g)
        rapor.append(g.rename_axis("grup").reset_index().assign(degisken=alan))
    pd.concat(rapor).to_csv(d/"eksik_analizi.csv",index=False)

    # Model adaylarına gerçek kalkış ve varış bilgilerini eklemiyoruz.
    sonuc = eslestir(u,hava)
    print(sonuc._merge.value_counts())
    print(sonuc[alanlar].isna().sum())
    sonuc = sonuc.drop(columns="_merge")
    assert len(sonuc) == len(u) == ham.dep_delay.notna().sum()
    pd.testing.assert_frame_equal(sonuc[u.columns],u)
    assert (sonuc.hava_saati < sonuc.time_hour).all()
    dosya = d / "birlesik.csv"
    sonuc.to_csv(dosya,index=False)
    kontrol = pd.read_csv(dosya)
    assert kontrol.shape == sonuc.shape
    print(kontrol.shape, kontrol.gecikme.value_counts())
finally:
    print("kg CO2e",takip.stop())
