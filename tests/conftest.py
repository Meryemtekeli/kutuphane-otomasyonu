import os
import tempfile

# Ortam değişkenleri uygulama import edilmeden ÖNCE ayarlanmalı
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["SECRET_KEY"] = "yalnizca-testlerde-kullanilan-anahtar"
os.environ["ADMIN_SIFRE"] = "yalnizca-testlerde"

from datetime import datetime, timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import config, zaman  # noqa: E402
from app.main import admin_olustur, app  # noqa: E402
from app.veri.database import Base, SessionLocal, engine  # noqa: E402


class Saat:
    def __init__(self):
        self.t = datetime(2026, 10, 14, 12, 0)

    def ilerlet(self, **kw):
        self.t += timedelta(**kw)


@pytest.fixture(autouse=True)
def saat(monkeypatch):
    s = Saat()
    monkeypatch.setattr(zaman, "simdi", lambda: s.t)
    return s


@pytest.fixture(autouse=True)
def temiz_veritabani():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        admin_olustur(db)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def _giris(client, email, sifre):
    r = client.post("/auth/giris", json={"email": email, "sifre": sifre})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client):
    return _giris(client, config.ADMIN_EMAIL, config.ADMIN_SIFRE)


@pytest.fixture
def ogrenci_olustur(client):
    """Öğrenci kaydı + girişi yapar, Authorization başlığını döner."""
    sayac = {"n": 0}

    def olustur(ad="Ayşe Yılmaz"):
        sayac["n"] += 1
        n = sayac["n"]
        email = f"ogr{n}@ogr.firat.edu.tr"
        r = client.post("/auth/kayit", json={"ad_soyad": ad, "email": email, "sifre": "test-parolasi",
                                             "ogrenci_no": f"24054{n:04d}", "bolum": "Yazılım Müh."})
        assert r.status_code == 201, r.text
        return _giris(client, email, "test-parolasi")

    return olustur


@pytest.fixture
def kitap_ekle(client, admin):
    def ekle(isbn, baslik="Temiz Kod", adet=1, fiyat=100.0):
        r = client.post("/yonetici/kitaplar", headers=admin, json={
            "isbn": isbn, "baslik": baslik, "yazar": "Robert C. Martin", "kategori": "Yazılım",
            "fiyat": fiyat, "adet": adet})
        assert r.status_code == 201, r.text
        return r.json()

    return ekle
