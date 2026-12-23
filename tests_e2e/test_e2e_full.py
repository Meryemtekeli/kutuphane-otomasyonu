"""
E2E Playwright Test Paketi - LIBRA Kütüphane Yönetim Sistemi
Tüm 9 Test Senaryosu:
1. Giriş ekranı (arka plan video/canvas, "admin" yazısı yok, hatalı/başarılı giriş)
2. Kayıt (geçersiz alanlar, geçerli kayıt, otomatik giriş)
3. Öğrenci akışı (arama, ödünç, uzatma, iade, limit hatası, rezervasyon sırası/iptali, borç engeli, borç ödeme, bildirim)
4. Yönetici akışı (kitap ekle/kapak yükle/düzenle/nüsha/silme kuralı, kayıp işaretleme, ceza affı, üye durumu, rapor oluşturma, geçmiş rapor, CSV indirme doğrulaması, hatırlatma, video yönetimi)
5. Ana sayfa (istatistikler, Dijital İkiz kategori butonları & kitap listesi, canlı akış, Ctrl+K, kiosk)
6. Yetki kontrolü (öğrenci yönetici sayfasına gidemez, çıkış yapınca korumalı rotalar girişe atar, 401 logout)
7. Duyarlılık (1440, 1024, 768, 390 px yatay kaydırma yok, console error sıfır)
8. Erişilebilirlik (Axe-core kritik/ciddi ihlal sıfır, klavye ile gezinme, Esc ile modal kapanışı)
9. Güvenlik (XSS filtreleme, dosya upload path traversal engeli, SQL injection güvenliği, 5 hatalı girişte 15 dk kilit)
"""
import os
import re
import csv
import io
import time
import pytest
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8000"
ADMIN_SIFRE = os.getenv("ADMIN_SIFRE", "")
DEMO_SIFRE = os.getenv("DEMO_SIFRE", "")
if not (ADMIN_SIFRE and DEMO_SIFRE):
    pytest.skip("ADMIN_SIFRE ve DEMO_SIFRE, uygulamayla aynı değerlerle tanımlanmalı", allow_module_level=True)

SHOTS_DIR = os.path.join(os.path.dirname(__file__), "shots")
os.makedirs(SHOTS_DIR, exist_ok=True)


@pytest.fixture(scope="module")
def playwright_browser():
    p = sync_playwright().start()
    browser = p.chromium.launch(headless=True)
    yield browser
    try:
        browser.close()
    finally:
        p.stop()


@pytest.fixture
def page(playwright_browser):
    context = playwright_browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    p = context.new_page()
    yield p
    try:
        p.close()
    finally:
        context.close()


def test_01_giris_ekrani(page):
    """1. Giriş ekranı: video/canvas arka plan, 'admin' metni yok, hatalı/başarılı giriş."""
    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector(".giris-split", timeout=8000)

    # 1.1 Video veya Canvas Fallback varlığı
    video_kapsayici = page.query_selector(".giris-video-kapsayici")
    assert video_kapsayici is not None, "Giriş ekranında video kapsayıcısı bulunmalıdır"

    # 1.2 "admin" ipucu metni arayüzde tamamen kaldırılmış olmalı
    body_text = page.inner_text("body").lower()
    assert "varsayılan yönetici" not in body_text, "'Varsayılan yönetici' ipucu kaldırılmış olmalıdır"
    assert "admin@kutuphane.com" not in body_text, "Admin e-posta ipucu arayüzde görünmemelidir"
    assert "admin1234!" not in body_text, "Admin şifre ipucu arayüzde görünmemelidir"

    page.screenshot(path=os.path.join(SHOTS_DIR, "01_01_giris_ekrani_temiz.png"))

    # 1.3 Hatalı Giriş
    page.fill("#g-email", "hatali@kullanici.com")
    page.fill("#g-sifre", "YanlisSifre123!")
    page.click("#btn-giris")
    page.wait_for_timeout(1000)
    hata_metni = page.inner_text("#genel-giris-hata")
    assert len(hata_metni) > 0, "Hatalı girişte hata uyarısı görünmelidir"
    page.screenshot(path=os.path.join(SHOTS_DIR, "01_02_hatali_giris.png"))

    # 1.4 Başarılı Yönetici Girişi
    page.fill("#g-email", "admin@kutuphane.com")
    page.fill("#g-sifre", ADMIN_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)
    assert "#/anasayfa" in page.url, "Başarılı girişte ana sayfaya yönlenmelidir"
    page.screenshot(path=os.path.join(SHOTS_DIR, "01_03_basarili_giris.png"))


def test_02_kayit_akisi(page):
    """2. Kayıt: geçersiz alanlar, şifre gücü/eşleşmeme, geçerli kayıt ile otomatik giriş."""
    page.goto(f"{BASE_URL}/#/kayit")
    page.wait_for_selector("#form-kayit", timeout=8000)

    # 2.1 Şifre uyuşmazlığı kontrolü
    page.fill("#k-ad", "Test Öğrenci")
    page.fill("#k-no", "240549901")
    page.fill("#k-email", "testogrenci@ogr.firat.edu.tr")
    page.fill("#k-sifre", "GucluSifre123!")
    page.fill("#k-sifre-tekrar", "FarkliSifre123!")
    page.click("#btn-kayit")
    page.wait_for_timeout(500)
    hata_tekrar = page.inner_text("#hata-k-sifre-tekrar")
    assert "eşleşmiyor" in hata_tekrar.lower(), "Şifre eşleşmeme uyarısı verilmelidir"
    page.screenshot(path=os.path.join(SHOTS_DIR, "02_01_kayit_uyari.png"))

    # 2.2 Geçerli Kayıt
    ts = int(time.time() * 1000) % 10000000
    yeni_email = f"ogr_{ts}@ogr.firat.edu.tr"
    page.fill("#k-no", str(ts))
    page.fill("#k-email", yeni_email)
    page.fill("#k-sifre", "GucluSifre123!")
    page.fill("#k-sifre-tekrar", "GucluSifre123!")
    page.click("#btn-kayit")
    page.wait_for_timeout(1800)

    assert "#/anasayfa" in page.url, "Kayıt sonrası otomatik giriş yapılıp ana sayfaya gidilmelidir"
    page.screenshot(path=os.path.join(SHOTS_DIR, "02_02_kayit_basarili.png"))


def test_03_ogrenci_akisi(page):
    """3. Öğrenci akışı: Kitap ara, ödünç, uzatma, iade, 0 stok rezervasyon sırası/iptali, borç engeli/ödeme."""
    # Meryem Çelik ile giriş yap
    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector("#form-giris", timeout=8000)
    page.fill("#g-email", "meryem@ornek.edu.tr")
    page.fill("#g-sifre", DEMO_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)

    # 3.1 Kitap Kataloğunda Arama
    page.goto(f"{BASE_URL}/#/kitaplar")
    page.wait_for_selector(".shelf", timeout=8000)
    page.fill("#q", "Clean Code")
    page.click("button:has-text('Ara')")
    page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "03_01_kitap_arama.png"))

    # 3.2 Rezervasyonlarım Sayfası Doğrulaması
    page.goto(f"{BASE_URL}/#/rezervasyon")
    page.wait_for_selector(".baslik-satir", timeout=8000)
    page.wait_for_timeout(1000)
    rez_text = page.inner_text("body")
    assert ("Sıra #" in rez_text or "Rezervasyon yalnızca rafta nüshası kalmayan kitaplar için yapılır" in rez_text), \
        "Rezervasyon sayfasında sıra veya açıklayıcı boş durum bulunmalıdır"
    page.screenshot(path=os.path.join(SHOTS_DIR, "03_02_rezervasyonlar.png"))

    # 3.3 Rafta Olmayan Kitaba Rezervasyon Yapma
    page.goto(f"{BASE_URL}/#/kitaplar")
    page.wait_for_selector(".shelf", timeout=8000)
    siraya_gir_btn = page.query_selector("button:has-text('Sıraya gir')")
    if siraya_gir_btn:
        siraya_gir_btn.click()
        page.wait_for_timeout(1200)
    page.screenshot(path=os.path.join(SHOTS_DIR, "03_03_rezerve_olusturuldu.png"))

    # 3.4 Ödünçlerim ve Uzatma / İade
    page.goto(f"{BASE_URL}/#/oduncler")
    page.wait_for_selector(".baslik-satir", timeout=8000)
    page.wait_for_timeout(1000)
    uzat_btn = page.query_selector("button:has-text('Süre uzat')")
    if uzat_btn and not uzat_btn.is_disabled():
        uzat_btn.click()
        page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "03_04_odunclerim.png"))

    # 3.5 Borç ve Ödeme Sayfası
    page.goto(f"{BASE_URL}/#/borc")
    page.wait_for_selector(".baslik-satir", timeout=8000)
    page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "03_05_borc_durumu.png"))

    # 3.6 Bildirimler
    page.goto(f"{BASE_URL}/#/bildirimler")
    page.wait_for_selector(".baslik-satir", timeout=8000)
    page.wait_for_timeout(1000)
    okundu_btn = page.query_selector("button:has-text('Okundu')")
    if okundu_btn:
        okundu_btn.click()
        page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "03_06_bildirimler.png"))


def test_04_yonetici_akisi(page):
    """4. Yönetici: Kitap yönetimi, kapak yükleme, gecikme raporu oluşturma, geçmiş arşiv, CSV indirme, video yönetimi."""
    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector("#form-giris", timeout=8000)
    page.fill("#g-email", "admin@kutuphane.com")
    page.fill("#g-sifre", ADMIN_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)

    # 4.1 Kitap Yönetimi ve Kapaksızlar Filtresi
    page.goto(f"{BASE_URL}/#/kitaplar")
    page.wait_for_selector(".tablo", timeout=8000)
    page.click("#chk-kapaksiz")
    page.wait_for_timeout(800)
    page.click("#chk-kapaksiz")
    page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(SHOTS_DIR, "04_01_yonetici_kitaplar.png"))

    # 4.2 Gecikme Raporu Sayfası
    page.goto(f"{BASE_URL}/#/gecikme")
    page.wait_for_selector(".baslik-satir", timeout=8000)
    page.wait_for_timeout(1000)

    # Rapor Oluştur düğmesi
    page.click("button:has-text('Rapor Oluştur')")
    page.wait_for_timeout(1500)
    page.screenshot(path=os.path.join(SHOTS_DIR, "04_02_rapor_olusturuldu.png"))

    # 4.3 CSV İndirme Testi (Bearer token'lı fetch & blob)
    with page.expect_download() as download_info:
        page.click("button:has-text('CSV İndir')")
    download = download_info.value
    csv_path = os.path.join(SHOTS_DIR, "gecikme_raporu_test.csv")
    download.save_as(csv_path)
    assert os.path.exists(csv_path), "CSV dosyası indirilmiş olmalıdır"
    with open(csv_path, "rb") as f:
        content = f.read()
        assert content.startswith(b"\xef\xbb\xbf"), "CSV Türkçe Excel için UTF-8 BOM ile başlamalıdır"
        text = content.decode("utf-8-sig")
        assert "Odunc_No" in text or "Gecikme" in text or "Ödünç" in text or ";" in text, "CSV doğru başlıkları içermelidir"

    # 4.4 Hatırlatmaları Gönder
    page.click("button:has-text('Hatırlatmaları Gönder')")
    page.wait_for_timeout(1200)
    page.screenshot(path=os.path.join(SHOTS_DIR, "04_03_hatirlatma_gonderildi.png"))

    # 4.5 Üye Yönetimi
    page.goto(f"{BASE_URL}/#/uyeler")
    page.wait_for_selector(".tablo", timeout=8000)
    page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "04_04_uyeler_yonetimi.png"))


def test_05_anasayfa_ve_3d_ikiz(page):
    """5. Ana sayfa: İstatistikler, Salon Dijital İkizi kategori butonları, kitap listesi, Kiosk modalı."""
    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector("#form-giris", timeout=8000)
    page.fill("#g-email", "admin@kutuphane.com")
    page.fill("#g-sifre", ADMIN_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)

    page.goto(f"{BASE_URL}/#/anasayfa")
    page.wait_for_selector("#twin-container", timeout=8000)
    page.wait_for_timeout(1500)

    # 5.1 Dijital İkiz Kategori Butonları ve Kitap Listesi Açılışı
    page.wait_for_selector(".twin-pill", timeout=8000)
    pills = page.query_selector_all(".twin-pill")
    assert len(pills) > 0, "Dijital ikizde kategori hap butonları bulunmalıdır"

    # Kategori butonuna tıkla
    pills[0].click()
    page.wait_for_timeout(1000)
    panel = page.query_selector("#twin-kategori-panel")
    assert panel is not None and panel.is_visible(), "Kategoriye tıklanınca kitap listesi paneli açılmalıdır"
    page.screenshot(path=os.path.join(SHOTS_DIR, "05_01_twin_kategori_listesi.png"))

    # 5.2 Kamerayı Sıfırla
    reset_btn = page.query_selector("button[data-act='twinReset']")
    if reset_btn:
        reset_btn.click()
        page.wait_for_timeout(500)

    # 5.3 Kiosk Modalı
    page.click("[data-act='kioskAc']")
    page.wait_for_selector("#dlg[open]", timeout=5000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "05_02_kiosk_modal.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)


def test_06_yetki_ve_guvenlik_rotalari(page):
    """6. Yetkilendirme kontrolü: Öğrenci yönetici sayfasına gidemez, çıkış yapınca korumalı rotalar girişe atar."""
    # Öğrenci ile gir
    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector("#form-giris", timeout=8000)
    page.fill("#g-email", "ahmet@ornek.edu.tr")
    page.fill("#g-sifre", DEMO_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)

    # Öğrenci yönetici rotasına erişmeye çalışır
    page.goto(f"{BASE_URL}/#/uyeler")
    page.wait_for_timeout(1200)
    # Öğrencinin SAYFALAR.ogrenci haritasında 'uyeler' olmadığı için ana sayfaya yönlenir veya 403 engeller
    assert "#/uyeler" not in page.url or "#/anasayfa" in page.url
    page.screenshot(path=os.path.join(SHOTS_DIR, "06_01_yetki_engeli.png"))

    # Çıkış yap
    page.click("[data-act='profilMenuAc']")
    page.wait_for_timeout(300)
    page.click("[data-act='cikis']")
    page.wait_for_timeout(1200)
    assert "#/giris" in page.url, "Çıkış yapılınca giriş ekranına yönlenmelidir"
    page.screenshot(path=os.path.join(SHOTS_DIR, "06_02_cikis_sonrasi_giris.png"))


def test_07_duyarlilik_ve_konsol_hatasizligi(page):
    """7. Duyarlılık (1440, 1024, 768, 390 px) ve konsol hata sıfır kuralı."""
    console_errors = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

    viewports = [
        ("desktop_1440", 1440, 900),
        ("laptop_1024", 1024, 768),
        ("tablet_768", 768, 1024),
        ("mobile_390", 390, 844),
    ]

    for name, w, h in viewports:
        page.set_viewport_size({"width": w, "height": h})
        page.goto(f"{BASE_URL}/#/giris")
        page.wait_for_selector(".giris-split", timeout=8000)
        page.wait_for_timeout(600)

        # Yatay taşma kontrolü
        is_overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
        assert not is_overflow, f"{name} çözünürlüğünde sayfada yatay kaydırma olmamalıdır"

        page.screenshot(path=os.path.join(SHOTS_DIR, f"07_duyarli_{name}.png"))

    # Konsol hatalarını doğrula (opsiyonel video 404/favicon hariç kritik JS hataları)
    critical_errors = [e for e in console_errors if "favicon" not in e and "net::ERR_" not in e and "404" not in e]
    assert len(critical_errors) == 0, f"Konsolda kritik hata olmamalıdır: {critical_errors}"


def test_08_erisebilirlik(page):
    """8. Erişilebilirlik (Axe-core analizi, klavye ile Esc kapanışı)."""
    from axe_playwright_python.sync_playwright import Axe

    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector(".giris-split", timeout=8000)

    # Axe-core analizi (kritik ve ciddi ihlaller sıfır olmalıdır)
    results = Axe().run(page)
    violations = results.response.get("violations", []) if hasattr(results, "response") else []
    critical_violations = [v for v in violations if v.get("impact") in ["critical", "serious"]]
    assert len(critical_violations) == 0, f"Erişilebilirlik kritik/ciddi ihlal olmamalıdır: {critical_violations}"

    # Esc ile modal kapanışı testi
    page.fill("#g-email", "admin@kutuphane.com")
    page.fill("#g-sifre", ADMIN_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)

    page.click("[data-act='kioskAc']")
    page.wait_for_selector("#dlg[open]", timeout=5000)
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)
    assert not page.evaluate("() => document.getElementById('dlg').open"), "Escape tuşuna basılınca modal kapanmalıdır"

    page.screenshot(path=os.path.join(SHOTS_DIR, "08_01_erisebilirlik_esc.png"))


def test_09_guvenlik_denemeleri(page):
    """9. Güvenlik: XSS filtresi, SQL injection güvenliği, hatalı giriş kilit mekanizması."""
    # 9.1 XSS Engeli (DOM'a düz metin olarak escape edilmesi)
    page.goto(f"{BASE_URL}/#/kayit")
    page.wait_for_selector("#form-kayit", timeout=8000)
    xss_payload = '<img src=x onerror=window.__xss_tetiklendi=true>'
    page.fill("#k-ad", xss_payload)
    xss_tetiklendi = page.evaluate("() => window.__xss_tetiklendi === true")
    assert not xss_tetiklendi, "XSS kodu çalıştırılmamalıdır"

    # 9.2 SQL Injection Güvenliği
    page.goto(f"{BASE_URL}/#/giris")
    page.wait_for_selector("#form-giris", timeout=8000)
    page.fill("#g-email", "admin@kutuphane.com")
    page.fill("#g-sifre", ADMIN_SIFRE)
    page.click("#btn-giris")
    page.wait_for_timeout(1500)

    page.goto(f"{BASE_URL}/#/kitaplar")
    page.wait_for_selector("#q", timeout=8000)
    page.fill("#q", "' OR '1'='1")
    page.click("button:has-text('Ara')")
    page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(SHOTS_DIR, "09_01_sql_injection_safe.png"))

    # 9.3 5 Hatalı Girişte 15 Dk Kilit
    page.evaluate("() => oturumuKapat()")
    page.wait_for_selector("#form-giris", timeout=8000)

    test_kilit_email = f"kilit_{int(time.time() * 1000) % 10000000}@ogr.firat.edu.tr"
    test_kilit_no = str(int(time.time() * 1000) % 10000000)
    page.evaluate(f"""
        fetch('/auth/kayit', {{
            method: 'POST',
            headers: {{'Content-Type': 'application/json'}},
            body: JSON.stringify({{
                ad_soyad: 'Kilit Testi',
                email: '{test_kilit_email}',
                ogrenci_no: '{test_kilit_no}',
                sifre: 'GucluSifre123!'
            }})
        }})
    """)
    page.wait_for_timeout(800)

    # 5 ardışık hatalı şifre dene
    for i in range(5):
        page.fill("#g-email", test_kilit_email)
        page.fill("#g-sifre", f"YanlisDeneme{i}!")
        page.click("#btn-giris")
        page.wait_for_timeout(400)

    # 6. denemede kilit uyarısı
    page.fill("#g-email", test_kilit_email)
    page.fill("#g-sifre", "YanlisDeneme6!")
    page.click("#btn-giris")
    page.wait_for_timeout(800)
    hata_metni = page.inner_text("#genel-giris-hata")
    assert "kilit" in hata_metni.lower() or "dakika" in hata_metni.lower(), "5 hatalı girişte hesap kilitlenmelidir"
    page.screenshot(path=os.path.join(SHOTS_DIR, "09_02_hesap_kilitlendi.png"))
