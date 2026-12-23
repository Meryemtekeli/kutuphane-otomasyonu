import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import config, model  # noqa: F401  (modeller tablo oluşturmadan önce yüklenmeli)
from .arayuz import auth, kitaplar, ogrenci, yonetici
from .errors import KutuphaneHatasi
from .servis import auth_service
from .veri import depolar
from .veri.database import Base, SessionLocal, engine


def admin_olustur(db: Session) -> None:
    """İlk kurulumda yöneticiyi oluşturur.

    ADMIN_SIFRE verilmediyse rastgele bir şifre üretir ve yalnızca bu sefer konsola yazar.
    """
    if depolar.kullanici_by_email(db, config.ADMIN_EMAIL):
        return
    sifre = config.ADMIN_SIFRE or secrets.token_urlsafe(12)
    auth_service.yonetici_olustur(db, "Sistem Yöneticisi", config.ADMIN_EMAIL, sifre, "SCL-001")
    db.commit()
    if not config.ADMIN_SIFRE:
        print(f"\n*** Yönetici hesabı oluşturuldu ***\n    E-posta: {config.ADMIN_EMAIL}\n    Şifre: {sifre}\n"
              "    Bu şifre bir daha gösterilmez, giriş yapınca değiştirin.\n", flush=True)


from sqlalchemy import inspect, text

@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    with engine.connect() as conn:
        try:
            cols = [c["name"] for c in inspect(conn).get_columns("kitap")]
            if "kapak_dosya" not in cols:
                conn.execute(text("ALTER TABLE kitap ADD COLUMN kapak_dosya VARCHAR(255)"))
                conn.commit()
        except Exception:
            pass
    with SessionLocal() as db:
        admin_olustur(db)
    yield


app = FastAPI(title="Online Kütüphane Yönetim Sistemi", version="1.0.0", lifespan=lifespan)


@app.exception_handler(KutuphaneHatasi)
async def kutuphane_hatasi(_: Request, hata: KutuphaneHatasi):
    return JSONResponse(status_code=hata.durum_kodu, content={"detail": str(hata)})


@app.middleware("http")
async def cache_kontrol(request: Request, call_next):
    resp = await call_next(request)
    p = request.url.path
    if p == "/" or p.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "0"
    return resp


app.include_router(auth.router)
app.include_router(kitaplar.router)
app.include_router(ogrenci.router)
app.include_router(yonetici.router)


STATIK = Path(__file__).parent / "static"
KAPAKLAR = STATIK / "uploads" / "kapaklar"
MEDYA = STATIK / "uploads" / "medya"
KAPAKLAR.mkdir(parents=True, exist_ok=True)
MEDYA.mkdir(parents=True, exist_ok=True)

app.mount("/uploads/medya", StaticFiles(directory=MEDYA), name="medya")
app.mount("/uploads", StaticFiles(directory=KAPAKLAR), name="uploads")
app.mount("/static", StaticFiles(directory=STATIK), name="static")


@app.get("/ayarlar/arkaplan", tags=["Ayarlar"])
def arkaplan_getir():
    with SessionLocal() as db:
        ayar = db.get(model.Ayar, "arkaplan_video")
        if ayar and ayar.deger:
            p = MEDYA / ayar.deger
            if p.is_file():
                return {"video_url": f"/uploads/medya/{ayar.deger}"}
        # Varsayılan dosya kontrolleri
        if (STATIK / "media" / "giris-arkaplan.mp4").is_file():
            return {"video_url": "/static/media/giris-arkaplan.mp4"}
        if (STATIK / "media" / "giris-arkaplan.webm").is_file():
            return {"video_url": "/static/media/giris-arkaplan.webm"}
        return {"video_url": None}


@app.get("/", include_in_schema=False)
def arayuz():
    return FileResponse(STATIK / "index.html")


@app.get("/saglik", tags=["Sistem"])
def saglik():
    return {"sistem": "Online Kütüphane Yönetim Sistemi", "durum": "çalışıyor", "dokuman": "/docs"}
