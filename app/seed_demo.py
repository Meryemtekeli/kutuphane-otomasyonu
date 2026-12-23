"""Demo verisi yükleyici.
Çalıştırmak için: python -m app.seed_demo
"""
import secrets
from datetime import timedelta

from . import config, zaman
from .model import NushaDurum, UyeDurum, Ceza
from .servis import auth_service, ceza_service, kitap_service, odunc_service, bildirim_service, rapor_service
from .veri import depolar
from .veri.database import SessionLocal, db_guncelle
from .main import admin_olustur


def demo_veri_yukle() -> None:
    print("Veritabanı tabloları ve kolonları güncelleniyor...")
    db_guncelle()

    with SessionLocal() as db:
        admin_olustur(db)

        # 1. Kitaplar (10 adet, farklı kategoriler)
        kitaplar_veri = [
            ("9789750719387", "Simyacı", "Paulo Coelho", "Edebiyat", "Can Yayınları", 120.0, 3),
            ("9789750504785", "Kürk Mantolu Madonna", "Sabahattin Ali", "Edebiyat", "YKY", 95.0, 4),
            ("9780132350884", "Clean Code: Temiz Kod", "Robert C. Martin", "Mühendislik", "Prentice Hall", 320.0, 3),
            ("9780201616224", "The Pragmatic Programmer", "Andrew Hunt", "Mühendislik", "Addison-Wesley", 340.0, 2),
            ("9789752115149", "1984", "George Orwell", "Bilim Kurgu", "Can Yayınları", 110.0, 4),
            ("9786053600619", "Cesur Yeni Dünya", "Aldous Huxley", "Bilim Kurgu", "İthaki Yayınları", 130.0, 2),
            ("9789753424127", "İnsan Ne İle Yaşar?", "Lev Tolstoy", "Felsefe", "İletişim", 85.0, 5),
            ("9786052957929", "Sokrates'in Savunması", "Platon", "Felsefe", "İş Bankası", 75.0, 3),
            ("9789750738609", "Dönüşüm", "Franz Kafka", "Psikoloji", "Can Yayınları", 90.0, 4),
            ("9786052952870", "Bilinmeyen Bir Kadının Mektubu", "Stefan Zweig", "Sanat", "İş Bankası", 70.0, 3),
        ]

        eklenen_kitaplar = []
        for isbn, baslik, yazar, kat, yayinevi, fiyat, adet in kitaplar_veri:
            var_mi = depolar.kitap_by_isbn(db, isbn, sadece_aktif=False)
            if not var_mi:
                k = kitap_service.ekle(db, isbn=isbn, baslik=baslik, yazar=yazar, kategori=kat,
                                      yayinevi=yayinevi, fiyat=fiyat, adet=adet)
                eklenen_kitaplar.append(k)
            else:
                eklenen_kitaplar.append(var_mi)
        db.commit()
        print(f"-> 10 kitap hazır.")

        # 2. Öğrenciler (4 adet)
        demo_sifre = config.DEMO_SIFRE or secrets.token_urlsafe(9)
        ogrenciler_veri = [
            ("Ahmet Yılmaz", "ahmet@ornek.edu.tr", demo_sifre, "900000001", "Yazılım Mühendisliği"),
            ("Ayşe Demir", "ayse@ornek.edu.tr", demo_sifre, "900000002", "Bilgisayar Mühendisliği"),
            ("Mehmet Kaya", "mehmet@ornek.edu.tr", demo_sifre, "900000003", "Elektrik-Elektronik Müh."),
            ("Meryem Çelik", "meryem@ornek.edu.tr", demo_sifre, "900000004", "Yapay Zeka Mühendisliği"),
        ]

        ogrenciler = []
        yeni_ogrenci = False
        for ad, email, sifre, no, bolum in ogrenciler_veri:
            ogr = depolar.kullanici_by_email(db, email)
            if not ogr:
                yeni_ogrenci = True
                ogr = auth_service.kayit(db, ad_soyad=ad, email=email, sifre=sifre, ogrenci_no=no, bolum=bolum)
            ogrenciler.append(ogr)
        db.commit()
        print(f"-> 4 öğrenci hazır.")

        # 3. Ödünç / İade / Ceza ve Rezervasyon Hareketleri
        ogr1, ogr2, ogr3, ogr4 = ogrenciler
        bugun = zaman.bugun()

        # Demo verisinin her zaman temiz kurulabilmesi için öğrencilerin eski borçlarını sıfırla
        for ogr in [ogr1, ogr2, ogr3, ogr4]:
            for c in depolar.ogrenci_cezalari(db, ogr.id):
                if c.kalan_borc > 0:
                    c.affedildi = True
        db.commit()

        # Kitaplar:
        # eklenen_kitaplar[0]: Simyacı (3 nüsha)
        # eklenen_kitaplar[1]: Kürk Mantolu Madonna (4 nüsha)
        # eklenen_kitaplar[2]: Clean Code (3 nüsha)
        # eklenen_kitaplar[3]: The Pragmatic Programmer (2 nüsha) -> HEPSİ ÖDÜNÇTE (0/2)
        # eklenen_kitaplar[4]: 1984 (4 nüsha)
        # eklenen_kitaplar[5]: Cesur Yeni Dünya (2 nüsha) -> HEPSİ ÖDÜNÇTE (0/2)

        # 1. Tamamen ödünçte kitap: "Cesur Yeni Dünya" (2 adet)
        # Ahmet ve Ayşe ödünç alır
        try:
            if not depolar.ayni_kitap_oduncte_mi(db, ogr1.id, eklenen_kitaplar[5].id):
                odunc_service.odunc_ver(db, ogr1, eklenen_kitaplar[5].isbn)
            if not depolar.ayni_kitap_oduncte_mi(db, ogr2.id, eklenen_kitaplar[5].id):
                odunc_service.odunc_ver(db, ogr2, eklenen_kitaplar[5].isbn)
        except Exception as e:
            print(f"Uyarı (Cesur Yeni Dünya): {e}")

        # 2. Tamamen ödünçte kitap: "The Pragmatic Programmer" (2 adet)
        # Mehmet ve Meryem ödünç alır
        try:
            if not depolar.ayni_kitap_oduncte_mi(db, ogr3.id, eklenen_kitaplar[3].id):
                odunc_service.odunc_ver(db, ogr3, eklenen_kitaplar[3].isbn)
            if not depolar.ayni_kitap_oduncte_mi(db, ogr4.id, eklenen_kitaplar[3].id):
                odunc_service.odunc_ver(db, ogr4, eklenen_kitaplar[3].isbn)
        except Exception as e:
            print(f"Uyarı (The Pragmatic Programmer): {e}")

        # Meryem "Cesur Yeni Dünya" için sıraya girer (Rezervasyon!)
        if not depolar.aktif_rezervasyon(db, ogr4.id, eklenen_kitaplar[5].id):
            odunc_service.rezervasyon_olustur(db, ogr4, eklenen_kitaplar[5].isbn)

        # Ahmet "Clean Code" ödünç aldı
        if not depolar.ayni_kitap_oduncte_mi(db, ogr1.id, eklenen_kitaplar[2].id):
            odunc_service.odunc_ver(db, ogr1, eklenen_kitaplar[2].isbn)

        # Ayşe ödünç aldı ve iade etti (geçmiş işlem)
        if not depolar.ayni_kitap_oduncte_mi(db, ogr2.id, eklenen_kitaplar[0].id):
            o_simyaci = odunc_service.odunc_ver(db, ogr2, eklenen_kitaplar[0].isbn)
            odunc_service.iade_et(db, ogr2, o_simyaci.id)

        # Mehmet gecikmiş bir ödünç (son_teslim_tarihi 3 gün önce) -> Kürk Mantolu Madonna
        if not depolar.ayni_kitap_oduncte_mi(db, ogr3.id, eklenen_kitaplar[1].id):
            o_madonna = odunc_service.odunc_ver(db, ogr3, eklenen_kitaplar[1].isbn)
            o_madonna.son_teslim_tarihi = bugun - timedelta(days=3)
            bildirim_service.gonder(db, ogr3.id, f"'{o_madonna.baslik}' 3 gündür gecikmiş. Lütfen iade edin, ceza işliyor.")

        # Başlangıç bildirimleri
        bildirim_service.gonder(db, ogr1.id, "Kütüphanemize hoş geldiniz! 15 gün içinde kitaplarınızı teslim etmeyi unutmayın.")
        bildirim_service.gonder(db, ogr2.id, "'Simyacı' başarıyla iade edildi.")
        bildirim_service.gonder(db, ogr4.id, "'Cesur Yeni Dünya' için rezervasyon sıranız oluşturuldu (1. sıradasınız).")

        # Örnek gecikme raporu oluştur
        rapor_service.gecikme_raporu_al(db)

        db.commit()
        print("-> Ödünçler, 0 stoklu kitaplar, rezervasyonlar ve raporlar başarıyla oluşturuldu.")
        print("\nDemo veri başarıyla yüklendi!")
        if yeni_ogrenci:
            print(f"Demo öğrenci şifresi: {demo_sifre}  (örnek hesap: mehmet@ornek.edu.tr)")
        else:
            print("Demo öğrenciler zaten vardı, şifreleri değişmedi.")


if __name__ == "__main__":
    demo_veri_yukle()
