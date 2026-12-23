from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..model import Kullanici
from ..servis import kitap_service
from ..veri.database import get_db
from .deps import aktif_kullanici
from ..veri import depolar
from .schemas import KitapCevap, KitapDetayCevap

router = APIRouter(prefix="/kitaplar", tags=["Kitap arama"])


@router.get("", response_model=list[KitapCevap])
def ara(anahtar: str = "", kriter: str = Query("baslik", description="baslik | yazar | isbn | kategori"),
        sadece_musait: bool = False, db: Session = Depends(get_db),
        _: Kullanici = Depends(aktif_kullanici)):
    return kitap_service.ara(db, anahtar, kriter, sadece_musait)


@router.get("/{isbn}", response_model=KitapDetayCevap)
def detay(isbn: str, db: Session = Depends(get_db), _: Kullanici = Depends(aktif_kullanici)):
    kitap = kitap_service.getir(db, isbn)
    bekleyen = len(depolar.bekleyen_rezervasyonlar(db, kitap.id))
    return {
        "isbn": kitap.isbn,
        "baslik": kitap.baslik,
        "yazar": kitap.yazar,
        "kategori": kitap.kategori,
        "yayinevi": kitap.yayinevi,
        "fiyat": kitap.fiyat,
        "toplam_adet": kitap.toplam_adet,
        "mevcut_adet": kitap.mevcut_adet,
        "musait": kitap.musait,
        "kapak_dosya": kitap.kapak_dosya,
        "kapak_url": kitap.kapak_url,
        "nushalar": [{"id": n.id, "barkod": n.barkod, "durum": n.durum.value} for n in kitap.nushalar],
        "bekleyen_rezervasyon_sayisi": bekleyen,
    }

