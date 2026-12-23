<div align="center">

# 📚 LIBRA

**Ödünçten gecikme cezasına, rezervasyondan raporlamaya uçtan uca kütüphane otomasyonu**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Three.js](https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=threedotjs&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge)

![Yönetici paneli](docs/ekranlar/yonetici-panel.jpg)

</div>

---

## 📌 Genel Bakış

LIBRA, öğrencilerin kitap arayıp ödünç aldığı, yöneticilerin envanteri, üyeleri ve cezaları yönettiği bir web uygulamasıdır. Backend FastAPI ile katmanlı mimaride, arayüz ise derleme adımı gerektirmeyen saf JavaScript ile geliştirilmiştir.

## 📸 Ekran Görüntüleri

| Giriş | Öğrenci kataloğu |
|---|---|
| ![Giriş ekranı](docs/ekranlar/giris.jpg) | ![Kitap kataloğu](docs/ekranlar/ogrenci-katalog.jpg) |

| Kitap yönetimi | Ödünç ve iade |
|---|---|
| ![Kitap yönetimi](docs/ekranlar/kitap-yonetimi.jpg) | ![Ödünç ve iade yönetimi](docs/ekranlar/odunc-yonetimi.jpg) |

| Canlı akış ve 3D salon | Gecikme raporu |
|---|---|
| ![Saatlik yoğunluk, canlı akış ve 3D salon](docs/ekranlar/salon-3d.jpg) | ![Gecikme ve ceza raporu](docs/ekranlar/gecikme-raporu.jpg) |

<div align="center">

**Mobil görünüm**

<img src="docs/ekranlar/mobil-anasayfa.jpg" alt="Mobil ana sayfa" width="230"/> <img src="docs/ekranlar/mobil-odunc.jpg" alt="Mobil ödünç ekranı" width="230"/>

</div>

## ✨ Özellikler

| Öğrenci | Yönetici |
|---|---|
| Kitap, yazar veya ISBN ile arama | Kitap, nüsha ve kapak fotoğrafı yönetimi |
| Ödünç alma, iade ve süre uzatma | Aktif ödünçler, iade alma, kayıp işaretleme |
| Stokta olmayan kitap için sıraya girme | Üye bloklama, aktif etme, mezun etme |
| Borç görüntüleme, kısmi veya tam ödeme | Ceza takibi ve gerekçeli af |
| Bildirimler | Gecikme raporu, CSV dışa aktarma |

**İş kuralları**

- Aynı anda en fazla 3 kitap, 15 gün süre, bir kez 7 gün uzatma
- Gecikme cezası günlük 5 TL, kitap bedelini aşamaz
- Sırası gelen öğrencinin kitabı alması için 48 saati vardır
- Ödenmemiş borcu olan öğrenci yeni kitap alamaz

## 🔐 Güvenlik

- Kodda varsayılan şifre veya oturum anahtarı bulunmaz, ilk kurulumda rastgele üretilir
- Şifreler bcrypt ile saklanır, oturumlar JWT ile yönetilir
- 5 hatalı girişte hesap 15 dakika kilitlenir
- Öğrenci ve yönetici yetkileri sunucu tarafında ayrılır
- Kapak yüklemede boyut sınırı, dosya içeriği doğrulaması ve rastgele dosya adı kullanılır

## 🏗️ Mimari

```mermaid
flowchart LR
    U["Web arayüzü<br/>JavaScript + Three.js"] -->|REST + JWT| A["arayuz<br/>uçlar ve yetki"]
    A --> S["servis<br/>iş kuralları"]
    S --> V["veri<br/>sorgular"]
    V --> M["model<br/>varlıklar"]
    M --> D[(SQLite / PostgreSQL)]
```

## 🚀 Kurulum ve Çalıştırma

> **Gereksinim:** Python 3.10+

```cmd
git clone https://github.com/Meryemtekeli/kutuphane-otomasyonu.git
cd kutuphane-otomasyonu
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m app.seed_demo
uvicorn app.main:app --reload
```

- Uygulama: http://127.0.0.1:8000
- API dokümanı: http://127.0.0.1:8000/docs

**Giriş bilgileri**

Repoda hazır şifre yoktur. `seed_demo` ilk çalıştığında yönetici ve demo öğrenciler için rastgele şifre üretir ve yalnızca bir kez konsola yazar.

| Rol | E-posta |
|---|---|
| Yönetici | `admin@kutuphane.com` |
| Öğrenci | `mehmet@ornek.edu.tr` |

Şifreleri kendiniz belirlemek için ilk çalıştırmadan önce `ADMIN_SIFRE` ve `DEMO_SIFRE` ortam değişkenlerini tanımlayın.

> ⚠️ Uygulamayı internete açarken `SECRET_KEY` ve `ADMIN_SIFRE` değerlerini ortam değişkeniyle verin ve demo verisini yüklemeyin. PostgreSQL için `DATABASE_URL` tanımlayıp `psycopg2-binary` paketini kurun.

## 🧪 Testler

```cmd
pip install -r requirements-dev.txt
pytest tests --cov=app
```

30 birim ve entegrasyon testi iş kurallarını doğrular. 9 uçtan uca test ise giriş, ödünç, yetki, mobil uyum, erişilebilirlik ve güvenlik akışlarını gerçek tarayıcıda dener:

```cmd
playwright install chromium
set DATABASE_URL=sqlite:///./e2e.db
set ADMIN_SIFRE=yerel-deneme-1
set DEMO_SIFRE=yerel-deneme-2
python -m app.seed_demo
uvicorn app.main:app
```

Uygulama açıkken ikinci bir pencerede:

```cmd
set ADMIN_SIFRE=yerel-deneme-1
set DEMO_SIFRE=yerel-deneme-2
pytest tests_e2e
```

## 📂 Proje Yapısı

```
app/
├── arayuz/       # REST uçları, şemalar, yetki kontrolü
├── servis/       # Ödünç, ceza, rezervasyon, bildirim, rapor
├── veri/         # Veritabanı bağlantısı ve sorgular
├── model/        # Varlık sınıfları
├── static/       # Web arayüzü
└── seed_demo.py  # Demo verisi
tests/            # Birim ve entegrasyon testleri
tests_e2e/        # Playwright testleri
docs/             # API listesi ve ekran görüntüleri
```

Tüm uçların listesi: [docs/API.md](docs/API.md)

## 🛠️ Kullanılan Teknolojiler

- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic
- **Güvenlik:** bcrypt, PyJWT
- **Arayüz:** HTML, CSS, JavaScript, Three.js
- **Veritabanı:** SQLite (geliştirme), PostgreSQL desteği
- **Test:** Pytest, Playwright, axe-core
