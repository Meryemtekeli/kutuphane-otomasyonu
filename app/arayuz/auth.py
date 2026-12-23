from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..model import Kullanici
from ..servis import auth_service
from ..veri.database import get_db
from .deps import aktif_kullanici
from .schemas import GirisIstek, KayitIstek, KullaniciCevap, SifreDegistirIstek, TokenCevap

router = APIRouter(prefix="/auth", tags=["Kimlik"])


@router.post("/kayit", response_model=KullaniciCevap, status_code=201)
def kayit(istek: KayitIstek, db: Session = Depends(get_db)):
    ogrenci = auth_service.kayit(db, **istek.model_dump())
    db.commit()
    return ogrenci


@router.post("/giris", response_model=TokenCevap)
def giris(istek: GirisIstek, db: Session = Depends(get_db)):
    token = auth_service.giris(db, istek.email, istek.sifre)
    db.commit()
    return TokenCevap(access_token=token)


@router.get("/ben", response_model=KullaniciCevap)
def ben(kullanici: Kullanici = Depends(aktif_kullanici)):
    return kullanici


@router.post("/sifre-degistir", status_code=204)
def sifre_degistir(istek: SifreDegistirIstek, kullanici: Kullanici = Depends(aktif_kullanici),
                   db: Session = Depends(get_db)):
    auth_service.sifre_degistir(db, kullanici, istek.eski, istek.yeni)
    db.commit()
