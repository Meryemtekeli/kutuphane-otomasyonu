from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import BulunamadiHatasi, IsKuraliHatasi
from ..model import Kitap, Nusha
from ..veri import depolar

KRITERLER = {"baslik": Kitap.baslik, "yazar": Kitap.yazar, "isbn": Kitap.isbn, "kategori": Kitap.kategori}


def getir(db: Session, isbn: str) -> Kitap:
    kitap = depolar.kitap_by_isbn(db, isbn)
    if not kitap:
        raise BulunamadiHatasi("Kitap bulunamadı")
    return kitap


def ara(db: Session, anahtar: str = "", kriter: str = "baslik", sadece_musait: bool = False) -> list[Kitap]:
    kolon = KRITERLER.get(kriter)
    if kolon is None:
        raise IsKuraliHatasi(f"Geçersiz arama kriteri. Seçenekler: {', '.join(KRITERLER)}")
    q = select(Kitap).where(Kitap.aktif.is_(True))
    if anahtar:
        q = q.where(kolon.ilike(f"%{anahtar}%"))
    sonuc = list(db.scalars(q.order_by(Kitap.baslik)))
    return [k for k in sonuc if k.musait_mi()] if sadece_musait else sonuc


def _nusha_ekle(db: Session, kitap: Kitap, adet: int) -> None:
    sira = depolar.nusha_sayisi(db, kitap.id)
    for i in range(1, adet + 1):
        kitap.nushalar.append(Nusha(barkod=f"{kitap.isbn}-{sira + i:03d}"))
    db.flush()


def ekle(db: Session, isbn: str, baslik: str, yazar: str, kategori: str, yayinevi: str | None,
         fiyat: float, adet: int, kapak_dosya: str | None = None) -> Kitap:
    """Aynı ISBN varsa yeni kitap açmaz, nüsha sayısını artırır."""
    kitap = depolar.kitap_by_isbn(db, isbn, sadece_aktif=False)
    if kitap:
        kitap.aktif = True
        if kapak_dosya is not None:
            kitap.kapak_dosya = kapak_dosya
    else:
        kitap = Kitap(isbn=isbn, baslik=baslik, yazar=yazar, kategori=kategori, yayinevi=yayinevi,
                      fiyat=fiyat, kapak_dosya=kapak_dosya)
        db.add(kitap)
        db.flush()
    _nusha_ekle(db, kitap, adet)
    return kitap



def nusha_ekle(db: Session, isbn: str, adet: int) -> Kitap:
    kitap = getir(db, isbn)
    _nusha_ekle(db, kitap, adet)
    return kitap


def guncelle(db: Session, isbn: str, **alanlar) -> Kitap:
    kitap = getir(db, isbn)
    for ad, deger in alanlar.items():
        if deger is not None:
            setattr(kitap, ad, deger)
    db.flush()
    return kitap


def sil(db: Session, isbn: str) -> None:
    """Aktif ödüncü veya rezerve edilmiş nüshası varsa silmez. Kayıtlar geçmiş için saklanır (pasif yapılır)."""
    kitap = getir(db, isbn)
    if depolar.kitabin_aktif_odunc_sayisi(db, kitap.id) > 0:
        raise IsKuraliHatasi("Kitabın şu an ödünçte olan nüshaları var, silinemez")
    if depolar.hazir_rezervasyonlar(db, kitap.id) or depolar.bekleyen_rezervasyonlar(db, kitap.id):
        raise IsKuraliHatasi("Kitap için açık rezervasyonlar var, silinemez")
    kitap.aktif = False
    db.flush()
