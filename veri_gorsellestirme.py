from pathlib import Path
from codecarbon import OfflineEmissionsTracker

dizin = Path(__file__).resolve().parent
cikti = dizin / "grafikler"
cikti.mkdir(exist_ok=True)
olcum = OfflineEmissionsTracker(country_iso_code="TUR", project_name="grafikler",
    output_dir=str(dizin), log_level="error")
olcum.start()
try:
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    sns.set_theme(style="whitegrid")
    mavi, turuncu = "#11677a", "#cd5426"
    f = pd.read_csv(dizin / "flights.csv")
    w = pd.read_csv(dizin / "weather.csv")
    # Hedefi bilinmeyen uçuşları oran hesabına katmıyoruz.
    u = f.dropna(subset=["dep_delay"]).copy()
    u["gecikti"] = u.dep_delay >= 15

    def grafik(baslik, notlar):
        fig, ax = plt.subplots(figsize=(11,6))
        fig.subplots_adjust(left=.13,right=.96,top=.83,bottom=.22)
        fig.text(.06,.91,baslik,fontsize=19,weight="bold",color="#17364b")
        fig.text(.06,.05,"NYC 2013   •   "+notlar,fontsize=10)
        ax.grid(axis="x",visible=False)
        return ax

    def kaydet(ad):
        plt.savefig(cikti / (ad+".png"),dpi=180)
        plt.close()

    sayi = u.gecikti.value_counts().reindex([False,True])
    ax = grafik("Kalkış gecikmesinin dağılımı","Gecikme bilgisi bulunan 328.521 uçuş  •  Erken kalkışlar ilk grupta.")
    bars = ax.bar(["15 dakikanın altında","15 dakika ve üzeri"],sayi,width=.55,color=[mavi,turuncu])
    ax.bar_label(bars,labels=[f"{n:,}  (%{100*n/len(u):.2f})".replace(","," ").replace(".",",") for n in sayi],padding=5)
    ax.set(ylim=(0,300000),ylabel="Uçuş sayısı")
    kaydet("01_sinif")

    # Payda her sütunun ait olduğu tablonun satır sayısıdır.
    eksik = pd.concat([f.isna().mean(),w.isna().mean()])*100
    eksik = eksik[eksik>0].sort_values()
    ax = grafik("Eksik kayıtların sütunlara göre oranı","Turuncu uçuş tablosunu, mavi hava tablosunu gösterir. Yalnızca eksik içeren sütunlar yer alır.")
    ax.grid(False)
    bars = ax.barh(eksik.index,eksik,color=[turuncu if k in f else mavi for k in eksik.index])
    ax.bar_label(bars,labels=[("%"+format(x,".3f" if x<.1 else ".2f")).replace(".",",") for x in eksik],padding=4,fontsize=10)
    ax.set_xlim(0,92)
    kaydet("02_eksik")

    for alan,ad,baslik in [("month","03_ay","Aylara"),("hour","04_saat","Planlanan yerel kalkış saatine"),("carrier","05_sirket","Havayolu koduna"),("origin","06_havalimani","Kalkış havalimanına")]:
        grup = u.groupby(alan).gecikti.agg(["mean","size"])
        if alan in ["carrier","origin"]:
            grup = grup.sort_values("mean")
        print(alan,grup.loc[grup["mean"].idxmax()].to_dict(),grup["mean"].idxmax(),grup["size"].min())
        etiket = [str(int(x)) if alan=="hour" else str(x) for x in grup.index]
        if alan=="month":
            etiket = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
        ax = grafik(baslik+" göre gecikme oranı","Eşik 15 dakika  •  Kesikli çizgi genel oranı gösterir (%22,19).  •  En az 100 uçuşu olmayan gruplar * ile işaretli.")
        oran = grup["mean"]*100
        bars = ax.bar([x+("*" if n<100 else "") for x,n in zip(etiket,grup["size"])],oran,color=[turuncu if x==oran.max() else mavi for x in oran])
        ax.axhline(u.gecikti.mean()*100,color="#333",ls="--",lw=1)
        ax.set(ylabel="Geciken uçuşlar (%)",ylim=(0,oran.max()*1.2))
        ax.bar_label(bars,labels=[f"{x:.1f}".replace(".",",") for x in oran],fontsize=9,padding=3)
        kaydet(ad)

    ax = grafik("Rüzgâr hızı ölçümlerinde sıra dışı değer","Tüm dolu kayıtlar korunmuştur. Yatay eksen yüksek değerlerde logaritmik olarak sıkıştırılmıştır.")
    ax.boxplot(w.wind_speed.dropna(),orientation="horizontal",patch_artist=True,boxprops={"facecolor":mavi})
    ax.set_xscale("symlog",linthresh=20)
    ax.set(yticks=[],xlabel="Rüzgâr hızı (mil/saat)",xlim=(-2,1600))
    ax.set_xticks([0,10,20,50,100,500,1000],["0","10","20","50","100","500","1000"])
    ax.text(1048,1.09,"EWR • 1.048,36",ha="right",color=turuncu)
    kaydet("07_ruzgar")

    ax = grafik("Kalkış gecikmeleri hangi aralıkta yoğunlaşıyor?","5 dakikalık aralıklar  •  Negatif süre erken kalkış demektir.  •  180 dakikayı aşan "+str((u.dep_delay>180).sum())+" uçuş grafik dışında.")
    ax.hist(u.dep_delay,bins=range(-45,181,5),color=mavi,edgecolor="white")
    ax.axvline(15,color=turuncu,ls="--",label="15 dakika eşiği")
    ax.legend()
    ax.set(xlabel="Kalkış gecikmesi (dakika)",ylabel="Uçuş sayısı")
    kaydet("08_gecikme")
finally:
    print("kg CO2e",olcum.stop())
