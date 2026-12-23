"""Uçtan uca iş kuralı testleri. Zaman, conftest'teki `saat` fixture'ı ile ilerletilir."""


# ------------------------------------------------------------------ kimlik / güvenlik
def test_kayit_giris_ve_yetki(client, ogrenci_olustur, admin):
    ogr = ogrenci_olustur()
    ben = client.get("/auth/ben", headers=ogr).json()
    assert ben["rol"] == "OGRENCI" and ben["durum"] == "AKTIF"
    # öğrenci yönetici uçlarına giremez, girişsiz hiçbir şeye girilmez
    assert client.get("/yonetici/istatistik", headers=ogr).status_code == 403
    assert client.get("/kitaplar").status_code == 401
    assert client.get("/yonetici/istatistik", headers=admin).status_code == 200


def test_ayni_email_ve_ogrenci_no_reddedilir(client, ogrenci_olustur):
    ogrenci_olustur()
    r = client.post("/auth/kayit", json={"ad_soyad": "Başka Biri", "email": "ogr1@ogr.firat.edu.tr",
                                         "sifre": "test-parolasi", "ogrenci_no": "999999"})
    assert r.status_code == 400


def test_5_hatali_giriste_hesap_kilitlenir(client, ogrenci_olustur, saat):
    ogrenci_olustur()
    for _ in range(5):
        r = client.post("/auth/giris", json={"email": "ogr1@ogr.firat.edu.tr", "sifre": "yanlis-sifre"})
        assert r.status_code == 401
    # doğru şifre bile kilitliyken girmez
    r = client.post("/auth/giris", json={"email": "ogr1@ogr.firat.edu.tr", "sifre": "test-parolasi"})
    assert r.status_code == 401 and "kilitli" in r.json()["detail"]
    saat.ilerlet(minutes=16)
    r = client.post("/auth/giris", json={"email": "ogr1@ogr.firat.edu.tr", "sifre": "test-parolasi"})
    assert r.status_code == 200


# ------------------------------------------------------------------ kitap yönetimi / arama
def test_kitap_ekle_nusha_ve_arama(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    kitap = kitap_ekle("9780132350884", "Temiz Kod", adet=2)
    assert kitap["toplam_adet"] == 2 and kitap["mevcut_adet"] == 2
    # aynı ISBN tekrar eklenirse yeni kitap açılmaz, nüsha artar
    kitap = kitap_ekle("9780132350884", "Temiz Kod", adet=1)
    assert kitap["toplam_adet"] == 3
    assert len(client.get("/kitaplar", headers=ogr, params={"anahtar": "temiz"}).json()) == 1
    assert len(client.get("/kitaplar", headers=ogr, params={"anahtar": "martin", "kriter": "yazar"}).json()) == 1
    assert client.get("/kitaplar", headers=ogr, params={"kriter": "yok"}).status_code == 400
    # güncelleme
    r = client.put("/yonetici/kitaplar/9780132350884", headers=admin, json={"kategori": "Mühendislik"})
    assert r.json()["kategori"] == "Mühendislik" and r.json()["baslik"] == "Temiz Kod"


# ------------------------------------------------------------------ ödünç alma kuralları
def test_odunc_stok_dusurur_iade_artirir(client, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    kitap_ekle("111111", adet=2)
    r = client.post("/odunc", headers=ogr, json={"isbn": "111111"})
    assert r.status_code == 201
    kayit = r.json()
    assert kayit["alis_tarihi"] == "2026-10-14" and kayit["son_teslim_tarihi"] == "2026-10-29"  # 15 gün
    assert client.get("/kitaplar/111111", headers=ogr).json()["mevcut_adet"] == 1
    r = client.post(f"/odunc/{kayit['id']}/iade", headers=ogr)
    assert r.status_code == 200 and r.json()["ceza"] is None
    assert client.get("/kitaplar/111111", headers=ogr).json()["mevcut_adet"] == 2
    assert client.post(f"/odunc/{kayit['id']}/iade", headers=ogr).status_code == 400  # ikinci iade


def test_ayni_kitap_iki_kez_ve_4_kitap_reddedilir(client, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    for i in range(4):
        kitap_ekle(f"20000{i}", baslik=f"Kitap {i}", adet=2)
    assert client.post("/odunc", headers=ogr, json={"isbn": "200000"}).status_code == 201
    assert client.post("/odunc", headers=ogr, json={"isbn": "200000"}).status_code == 400  # aynı kitap
    assert client.post("/odunc", headers=ogr, json={"isbn": "200001"}).status_code == 201
    assert client.post("/odunc", headers=ogr, json={"isbn": "200002"}).status_code == 201
    r = client.post("/odunc", headers=ogr, json={"isbn": "200003"})
    assert r.status_code == 400 and "en fazla 3" in r.json()["detail"]


def test_stok_yoksa_odunc_verilmez(client, ogrenci_olustur, kitap_ekle):
    a, b = ogrenci_olustur(), ogrenci_olustur("Mehmet Kaya")
    kitap_ekle("300000", adet=1)
    assert client.post("/odunc", headers=a, json={"isbn": "300000"}).status_code == 201
    r = client.post("/odunc", headers=b, json={"isbn": "300000"})
    assert r.status_code == 400 and "stokta yok" in r.json()["detail"]


# ------------------------------------------------------------------ gecikme, ceza, borç
def test_gec_iade_ceza_borc_ve_odeme(client, ogrenci_olustur, kitap_ekle, saat):
    ogr = ogrenci_olustur()
    kitap_ekle("400000", baslik="A", adet=1)
    kitap_ekle("400001", baslik="B", adet=1)
    kayit = client.post("/odunc", headers=ogr, json={"isbn": "400000"}).json()
    saat.ilerlet(days=18)          # son teslim 15. gün -> 3 gün gecikme
    r = client.post(f"/odunc/{kayit['id']}/iade", headers=ogr).json()
    assert r["ceza"]["gecikme_gunu"] == 3 and r["ceza"]["tutar"] == 15.0   # 3 x 5 TL
    ceza_id = r["ceza"]["id"]

    # borç varken yeni kitap alınamaz
    r = client.post("/odunc", headers=ogr, json={"isbn": "400001"})
    assert r.status_code == 400 and "borc" in r.json()["detail"].lower()
    assert client.get("/borc", headers=ogr).json()["toplam_borc"] == 15.0

    # parça parça ödeme, fazla ödeme reddedilir
    assert client.post(f"/ceza/{ceza_id}/ode", headers=ogr, json={"tutar": 5, "yontem": "NAKIT"}).json()["kalan_borc"] == 10.0
    assert client.post(f"/ceza/{ceza_id}/ode", headers=ogr, json={"tutar": 50}).status_code == 400
    r = client.post(f"/ceza/{ceza_id}/ode", headers=ogr, json={}).json()   # kalanın tamamı
    assert r["odendi_mi"] is True and r["kalan_borc"] == 0.0

    # borç bitti, artık alabilir
    assert client.post("/odunc", headers=ogr, json={"isbn": "400001"}).status_code == 201


def test_ceza_kitap_bedelini_gecemez(client, ogrenci_olustur, kitap_ekle, saat):
    ogr = ogrenci_olustur()
    kitap_ekle("410000", adet=1, fiyat=40.0)
    kayit = client.post("/odunc", headers=ogr, json={"isbn": "410000"}).json()
    saat.ilerlet(days=15 + 30)     # 30 gün x 5 = 150 TL ama kitap 40 TL
    r = client.post(f"/odunc/{kayit['id']}/iade", headers=ogr).json()
    assert r["ceza"]["tutar"] == 40.0


def test_baskasinin_cezasini_odeyemez_ve_kaydini_iade_edemez(client, ogrenci_olustur, kitap_ekle, saat):
    a, b = ogrenci_olustur(), ogrenci_olustur("Mehmet Kaya")
    kitap_ekle("420000", adet=1)
    kayit = client.post("/odunc", headers=a, json={"isbn": "420000"}).json()
    assert client.post(f"/odunc/{kayit['id']}/iade", headers=b).status_code == 403
    saat.ilerlet(days=20)
    ceza = client.post(f"/odunc/{kayit['id']}/iade", headers=a).json()["ceza"]
    assert client.post(f"/ceza/{ceza['id']}/ode", headers=b, json={}).status_code == 403


# ------------------------------------------------------------------ süre uzatma
def test_sure_uzatma_kurallari(client, ogrenci_olustur, kitap_ekle, saat):
    a, b = ogrenci_olustur(), ogrenci_olustur("Mehmet Kaya")
    kitap_ekle("500000", adet=1)
    kayit = client.post("/odunc", headers=a, json={"isbn": "500000"}).json()
    r = client.post(f"/odunc/{kayit['id']}/uzat", headers=a)
    assert r.status_code == 200 and r.json()["son_teslim_tarihi"] == "2026-11-05"   # +7 gün
    assert client.post(f"/odunc/{kayit['id']}/uzat", headers=a).status_code == 400  # ikinci kez olmaz

    kitap_ekle("500001", adet=1)
    k2 = client.post("/odunc", headers=a, json={"isbn": "500001"}).json()
    client.post("/rezervasyon", headers=b, json={"isbn": "500001"})                  # sırada biri var
    assert client.post(f"/odunc/{k2['id']}/uzat", headers=a).status_code == 400

    kitap_ekle("500002", adet=1)
    k3 = client.post("/odunc", headers=a, json={"isbn": "500002"}).json()
    saat.ilerlet(days=16)                                                            # gecikti
    assert client.post(f"/odunc/{k3['id']}/uzat", headers=a).status_code == 400


# ------------------------------------------------------------------ rezervasyon
def test_rezervasyon_sirasi_ve_hazir_nusha(client, ogrenci_olustur, kitap_ekle):
    a, b, c = ogrenci_olustur("Ali"), ogrenci_olustur("Berk"), ogrenci_olustur("Can")
    kitap_ekle("600000", adet=1)
    kayit = client.post("/odunc", headers=a, json={"isbn": "600000"}).json()
    # müsait kitap için rezervasyon gerekmez; stoksuzken yapılır
    rez_b = client.post("/rezervasyon", headers=b, json={"isbn": "600000"})
    assert rez_b.status_code == 201 and rez_b.json()["durum"] == "BEKLIYOR"
    assert client.post("/rezervasyon", headers=b, json={"isbn": "600000"}).status_code == 400  # tekrar olmaz

    client.post(f"/odunc/{kayit['id']}/iade", headers=a)       # iade -> sıradaki B'ye ayrılır
    assert client.get("/rezervasyon", headers=b).json()[0]["durum"] == "HAZIR"
    assert any("sizin için ayrıldı" in x["mesaj"] for x in client.get("/bildirimler", headers=b).json())

    # C araya giremez, nüsha B için ayrılmış
    assert client.post("/odunc", headers=c, json={"isbn": "600000"}).status_code == 400
    assert client.post("/odunc", headers=b, json={"isbn": "600000"}).status_code == 201
    assert client.get("/rezervasyon", headers=b).json()[0]["durum"] == "ALINDI"


def test_48_saat_dolunca_siradakine_gecer(client, ogrenci_olustur, kitap_ekle, saat):
    a, b, c = ogrenci_olustur("Ali"), ogrenci_olustur("Berk"), ogrenci_olustur("Can")
    kitap_ekle("610000", adet=1)
    kayit = client.post("/odunc", headers=a, json={"isbn": "610000"}).json()
    client.post("/rezervasyon", headers=b, json={"isbn": "610000"})
    client.post("/rezervasyon", headers=c, json={"isbn": "610000"})
    client.post(f"/odunc/{kayit['id']}/iade", headers=a)       # B'ye ayrıldı
    saat.ilerlet(hours=49)                                     # B almadı
    assert client.post("/odunc", headers=c, json={"isbn": "610000"}).status_code == 201   # sıra C'ye geçti
    assert client.get("/rezervasyon", headers=b).json()[0]["durum"] == "SURESI_DOLDU"


def test_rezervasyon_iptali_nushayi_siradakine_verir(client, ogrenci_olustur, kitap_ekle):
    a, b, c = ogrenci_olustur("Ali"), ogrenci_olustur("Berk"), ogrenci_olustur("Can")
    kitap_ekle("620000", adet=1)
    kayit = client.post("/odunc", headers=a, json={"isbn": "620000"}).json()
    rez_b = client.post("/rezervasyon", headers=b, json={"isbn": "620000"}).json()
    client.post("/rezervasyon", headers=c, json={"isbn": "620000"})
    client.post(f"/odunc/{kayit['id']}/iade", headers=a)
    assert client.delete(f"/rezervasyon/{rez_b['id']}", headers=b).json()["durum"] == "IPTAL"
    assert client.get("/rezervasyon", headers=c).json()[0]["durum"] == "HAZIR"


# ------------------------------------------------------------------ yönetici işlemleri
def test_kitap_silme_kurali(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    kitap_ekle("700000", adet=1)
    kayit = client.post("/odunc", headers=ogr, json={"isbn": "700000"}).json()
    assert client.delete("/yonetici/kitaplar/700000", headers=admin).status_code == 400   # ödünçte
    client.post(f"/odunc/{kayit['id']}/iade", headers=ogr)
    assert client.delete("/yonetici/kitaplar/700000", headers=admin).status_code == 204
    assert client.get("/kitaplar/700000", headers=ogr).status_code == 404                  # artık görünmez


def test_uye_blokla_ve_mezun(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    kitap_ekle("710000", adet=3)
    uye_id = client.get("/auth/ben", headers=ogr).json()["id"]
    assert client.post(f"/yonetici/uyeler/{uye_id}/mezun-et", headers=admin).status_code == 200
    assert client.post("/odunc", headers=ogr, json={"isbn": "710000"}).status_code == 400   # mezun alamaz
    client.post(f"/yonetici/uyeler/{uye_id}/blokla", headers=admin)
    assert client.get("/auth/ben", headers=ogr).status_code == 403                          # blokluyken erişim yok
    r = client.post("/auth/giris", json={"email": "ogr1@ogr.firat.edu.tr", "sifre": "test-parolasi"})
    assert r.status_code == 403
    client.post(f"/yonetici/uyeler/{uye_id}/aktif-et", headers=admin)
    assert client.get("/auth/ben", headers=ogr).status_code == 200


def test_ceza_affi(client, admin, ogrenci_olustur, kitap_ekle, saat):
    ogr = ogrenci_olustur()
    kitap_ekle("720000", adet=1)
    kayit = client.post("/odunc", headers=ogr, json={"isbn": "720000"}).json()
    saat.ilerlet(days=25)
    ceza = client.post(f"/odunc/{kayit['id']}/iade", headers=ogr).json()["ceza"]
    assert client.get("/borc", headers=ogr).json()["toplam_borc"] == 50.0
    assert client.post(f"/yonetici/ceza/{ceza['id']}/af", headers=ogr).status_code == 403
    assert client.post(f"/yonetici/ceza/{ceza['id']}/af", headers=admin).json()["kalan_borc"] == 0.0
    assert client.get("/borc", headers=ogr).json()["toplam_borc"] == 0.0


def test_kayip_kitap(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    kitap_ekle("730000", adet=2, fiyat=80.0)
    kayit = client.post("/odunc", headers=ogr, json={"isbn": "730000"}).json()
    ceza = client.post(f"/yonetici/odunc/{kayit['id']}/kayip", headers=admin).json()
    assert ceza["neden"] == "KAYIP" and ceza["tutar"] == 100.0        # 80 bedel + 20 işlem ücreti
    kitap = client.get("/kitaplar/730000", headers=ogr).json()
    assert kitap["toplam_adet"] == 1                                   # kayıp nüsha stoktan düştü


def test_gecikme_raporu_istatistik_ve_bildirimler(client, admin, ogrenci_olustur, kitap_ekle, saat):
    a, b = ogrenci_olustur("Ayşe"), ogrenci_olustur("Mehmet")
    kitap_ekle("740000", baslik="Gecikecek", adet=1, fiyat=100.0)
    kitap_ekle("740001", baslik="Zamanında", adet=1)
    client.post("/odunc", headers=a, json={"isbn": "740000"})
    client.post("/odunc", headers=b, json={"isbn": "740001"})

    saat.ilerlet(days=14)                                   # 14. gün: teslime 1 gün var -> hatırlatma
    r = client.post("/yonetici/bildirimleri-uret", headers=admin).json()
    assert r == {"hatirlatma": 2, "gecikme_uyarisi": 0}
    assert client.post("/yonetici/bildirimleri-uret", headers=admin).json() == {"hatirlatma": 0, "gecikme_uyarisi": 0}  # tekrar yok

    saat.ilerlet(days=4)                                    # 18. gün: ikisi de 3 gün gecikmiş
    rapor = client.get("/yonetici/gecikme-raporu", headers=admin).json()
    assert len(rapor["satirlar"]) == 2 and rapor["toplam_ceza"] == 30.0
    assert {s["gecikme_gunu"] for s in rapor["satirlar"]} == {3}
    assert client.get("/yonetici/gecikme-raporu", headers=a).status_code == 403

    client.post("/odunc/1/iade", headers=a)                 # biri iade etti -> ceza geliri için ödeme
    ceza = client.get("/borc", headers=a).json()["cezalar"][0]
    client.post(f"/ceza/{ceza['id']}/ode", headers=a, json={"tutar": 10})
    ist = client.get("/yonetici/istatistik", headers=admin).json()
    assert ist["aktif_odunc"] == 1 and ist["gecikmis_odunc"] == 1
    assert ist["toplam_ceza_geliri"] == 10.0 and ist["aktif_uye"] == 2
    assert ist["en_cok_okunanlar"][0]["odunc_sayisi"] == 1
    assert any("gecikmiş" in x["mesaj"] or "geç iade" in x["mesaj"] for x in client.get("/bildirimler", headers=a).json())


# ------------------------------------------------------------------ yönetici liste uçları (arayüz için)
def test_yonetici_odunc_ve_ceza_listeleri(client, admin, ogrenci_olustur, kitap_ekle, saat):
    ogr = ogrenci_olustur("Ayşe Yılmaz")
    kitap_ekle("800000", baslik="Listelenecek", adet=1)
    kayit = client.post("/odunc", headers=ogr, json={"isbn": "800000"}).json()

    oduncler = client.get("/yonetici/oduncler", headers=admin).json()
    assert len(oduncler) == 1 and oduncler[0]["ogrenci_adi"] == "Ayşe Yılmaz" and oduncler[0]["baslik"] == "Listelenecek"
    assert client.get("/yonetici/oduncler", headers=ogr).status_code == 403

    saat.ilerlet(days=20)                                    # 5 gün gecikme -> 25 TL
    client.post(f"/odunc/{kayit['id']}/iade", headers=admin)  # yönetici iade alabilir
    assert client.get("/yonetici/oduncler", headers=admin).json() == []
    cezalar = client.get("/yonetici/cezalar", headers=admin).json()
    assert len(cezalar) == 1 and cezalar[0]["kalan_borc"] == 25.0 and cezalar[0]["ogrenci_adi"] == "Ayşe Yılmaz"

    client.post(f"/yonetici/ceza/{cezalar[0]['id']}/af", headers=admin)
    assert client.get("/yonetici/cezalar", headers=admin).json() == []                          # borçlu yok
    assert len(client.get("/yonetici/cezalar", headers=admin, params={"sadece_borclu": False}).json()) == 1


def test_yonetici_hareketler(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur("Ali Veli")
    kitap_ekle("999001", baslik="Hareket Test", adet=2)
    client.post("/odunc", headers=ogr, json={"isbn": "999001"})

    r = client.get("/yonetici/hareketler", headers=admin)
    assert r.status_code == 200
    hareketler = r.json()
    assert len(hareketler) >= 1
    assert hareketler[0]["baslik"] == "Hareket Test"
    assert hareketler[0]["ogrenci_adi"] == "Ali Veli"
    assert client.get("/yonetici/hareketler", headers=ogr).status_code == 403


def test_kapak_yukle_ve_sil(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur()
    kitap_ekle("999111", baslik="Kapak Test", adet=1)

    # 1. Geçerli JPEG yükleme
    jpeg_veri = b"\xff\xd8\xff\xe0" + b"\x00" * 100
    r = client.post("/yonetici/kitaplar/999111/kapak", headers=admin,
                    files={"dosya": ("kapak.jpg", jpeg_veri, "image/jpeg")})
    assert r.status_code == 200
    cev = r.json()
    assert cev["kapak_dosya"] is not None and cev["kapak_dosya"].endswith(".jpg")
    assert "/uploads/" in cev["kapak_url"]

    # 2. Öğrenci kapak yükleyemez (403)
    r = client.post("/yonetici/kitaplar/999111/kapak", headers=ogr,
                    files={"dosya": ("kapak.jpg", jpeg_veri, "image/jpeg")})
    assert r.status_code == 403

    # 3. Yanlış tür / sahte uzantı (magic bytes tutmuyor) (400)
    fake_exe = b"MZ\x90\x00\x03\x00\x00\x00"
    r = client.post("/yonetici/kitaplar/999111/kapak", headers=admin,
                    files={"dosya": ("zararli.jpg", fake_exe, "image/jpeg")})
    assert r.status_code == 400 and "Geçersiz dosya formatı" in r.json()["detail"]

    # 4. 2 MB üzeri dosya reddedilir (400)
    buyuk_veri = b"\xff\xd8\xff\xe0" + b"\x00" * (2 * 1024 * 1024 + 10)
    r = client.post("/yonetici/kitaplar/999111/kapak", headers=admin,
                    files={"dosya": ("buyuk.jpg", buyuk_veri, "image/jpeg")})
    assert r.status_code == 400 and "2 MB" in r.json()["detail"]

    # 5. Olmayan ISBN (404)
    r = client.post("/yonetici/kitaplar/000000/kapak", headers=admin,
                    files={"dosya": ("kapak.jpg", jpeg_veri, "image/jpeg")})
    assert r.status_code == 404

    # 6. Kapak silme
    r = client.delete("/yonetici/kitaplar/999111/kapak", headers=admin)
    assert r.status_code == 200
    assert r.json()["kapak_dosya"] is None


def test_uye_detay_ve_tumunu_okundu(client, admin, ogrenci_olustur, kitap_ekle):
    ogr = ogrenci_olustur("Kemal")
    ben = client.get("/auth/ben", headers=ogr).json()
    uye_id = ben["id"]

    # Uye detay sorgusu
    r = client.get(f"/yonetici/uyeler/{uye_id}", headers=admin)
    assert r.status_code == 200
    detay = r.json()
    assert detay["uye"]["ad_soyad"] == "Kemal"
    assert "aktif_oduncler" in detay and "cezalar" in detay

    # Bildirim tümünü okundu yapma
    r = client.post("/bildirimler/tumunu-oku", headers=ogr)
    assert r.status_code == 200


def test_gecikme_raporu_csv(client, admin):
    r = client.get("/yonetici/gecikme-raporu/csv", headers=admin)
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "Odunc_ID" in r.text


def test_arayuz_dosyalari_sunuluyor(client):
    r = client.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"] and "/static/app.js" in r.text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/saglik").json()["durum"] == "çalışıyor"


def test_rezervasyon_kurallari_ve_sira(client, ogrenci_olustur, kitap_ekle, saat):
    a, b, c = ogrenci_olustur("Ali"), ogrenci_olustur("Burak"), ogrenci_olustur("Cem")
    kitap_ekle("660001", baslik="Rezerve Kitap", adet=1)

    # 1. Müsaitken rezervasyon yapılamaz (400)
    r = client.post("/rezervasyon", headers=a, json={"isbn": "660001"})
    assert r.status_code == 400 and "doğrudan ödünç" in r.json()["detail"]

    # A ödünç alır -> stok 0 olur
    client.post("/odunc", headers=a, json={"isbn": "660001"})

    # B sıraya girer -> sira 1
    rez_b = client.post("/rezervasyon", headers=b, json={"isbn": "660001"}).json()
    assert rez_b["sira"] == 1 and rez_b["durum"] == "BEKLIYOR"

    # B aynı kitaba 2. kez rezervasyon yapamaz
    assert client.post("/rezervasyon", headers=b, json={"isbn": "660001"}).status_code == 400

    # C sıraya girer -> sira 2
    rez_c = client.post("/rezervasyon", headers=c, json={"isbn": "660001"}).json()
    assert rez_c["sira"] == 2

    # Öğrencinin borcu varsa rezervasyon yapamaz
    kitap_ekle("660002", baslik="Borc Kitap", adet=1, fiyat=100.0)
    borclu = ogrenci_olustur("Borclu")
    k = client.post("/odunc", headers=borclu, json={"isbn": "660002"}).json()
    saat.ilerlet(days=20)
    client.post(f"/odunc/{k['id']}/iade", headers=borclu)
    assert client.get("/borc", headers=borclu).json()["toplam_borc"] > 0
    # Stok 0 olan kitaba rezerve denemesi -> borç engeli
    assert client.post("/rezervasyon", headers=borclu, json={"isbn": "660001"}).status_code == 400


def test_gecikme_raporu_gecmisi_ve_csv(client, admin, ogrenci_olustur, kitap_ekle, saat):
    ogr = ogrenci_olustur("Raporcu")
    kitap_ekle("670001", adet=1, fiyat=100.0)
    client.post("/odunc", headers=ogr, json={"isbn": "670001"})
    saat.ilerlet(days=20)

    # Rapor oluştur
    olustur_res = client.post("/yonetici/gecikme-raporu/olustur", headers=admin)
    assert olustur_res.status_code == 201
    rapor_id = olustur_res.json()["id"]

    # Geçmiş raporlar listesi
    liste_res = client.get("/yonetici/gecikme-raporlari", headers=admin)
    assert liste_res.status_code == 200
    assert any(r["id"] == rapor_id for r in liste_res.json())

    # Tekil rapor detayı
    detay_res = client.get(f"/yonetici/gecikme-raporlari/{rapor_id}", headers=admin)
    assert detay_res.status_code == 200
    assert detay_res.json()["id"] == rapor_id

    # CSV kontrolü (noktalı virgül ve BOM)
    csv_res = client.get("/yonetici/gecikme-raporu/csv", headers=admin)
    assert csv_res.status_code == 200
    assert csv_res.content.startswith(b"\xef\xbb\xbf")
    assert ";" in csv_res.text


def test_arkaplan_video_yonetimi(client, admin, ogrenci_olustur):
    ogr = ogrenci_olustur()

    # 1. Herkese açık GET uç kontrolü
    r = client.get("/ayarlar/arkaplan")
    assert r.status_code == 200

    # 2. Öğrenci video yükleyemez (403)
    mp4_veri = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 200
    r = client.post("/yonetici/ayarlar/arkaplan-video", headers=ogr,
                    files={"dosya": ("video.mp4", mp4_veri, "video/mp4")})
    assert r.status_code == 403

    # 3. Geçersiz format (magic bytes tutmuyor) (400)
    fake_video = b"NOT_A_VIDEO_DATA"
    r = client.post("/yonetici/ayarlar/arkaplan-video", headers=admin,
                    files={"dosya": ("sahte.mp4", fake_video, "video/mp4")})
    assert r.status_code == 400 and "Geçersiz video formatı" in r.json()["detail"]

    # 4. Geçerli MP4 yükleme
    r = client.post("/yonetici/ayarlar/arkaplan-video", headers=admin,
                    files={"dosya": ("giris.mp4", mp4_veri, "video/mp4")})
    assert r.status_code == 200
    url = r.json()["video_url"]
    assert "/uploads/medya/" in url

    # 5. Public get video_url döner
    r = client.get("/ayarlar/arkaplan")
    assert r.json()["video_url"] == url

    # 6. Silme
    r = client.delete("/yonetici/ayarlar/arkaplan-video", headers=admin)
    assert r.status_code == 200


# ------------------------------------------------------------------ varsayılan sır bulunmaması
def test_yonetici_sifresi_rastgele_uretilir(client, monkeypatch, capsys):
    """ADMIN_SIFRE yoksa rastgele şifre üretilir ve yalnızca ilk kurulumda gösterilir."""
    from app import config
    from app.main import admin_olustur
    from app.veri.database import SessionLocal

    monkeypatch.setattr(config, "ADMIN_SIFRE", None)
    monkeypatch.setattr(config, "ADMIN_EMAIL", "yeni-yonetici@kutuphane.com")
    with SessionLocal() as db:
        from app.model import Kullanici
        db.query(Kullanici).delete()
        db.commit()
        admin_olustur(db)
        sifre = capsys.readouterr().out.split("Şifre: ")[1].split()[0]
        admin_olustur(db)
        assert capsys.readouterr().out == ""   # ikinci açılışta gösterilmez

    assert len(sifre) >= 16
    giris = {"email": "yeni-yonetici@kutuphane.com", "sifre": sifre}
    assert client.post("/auth/giris", json=giris).status_code == 200
    assert client.post("/auth/giris", json={**giris, "sifre": "yanlis-sifre"}).status_code == 401


def test_gizli_anahtar_kuruluma_ozgu(monkeypatch, tmp_path):
    """SECRET_KEY yoksa her kurulum kendi anahtarını üretir ve yeniden başlatmada korur."""
    from app.config import _gizli_anahtar

    monkeypatch.delenv("SECRET_KEY")
    ilk = _gizli_anahtar(tmp_path / "a")
    assert len(ilk) >= 43
    assert _gizli_anahtar(tmp_path / "a") == ilk
    assert _gizli_anahtar(tmp_path / "b") != ilk
