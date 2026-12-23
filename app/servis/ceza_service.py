from sqlalchemy.orm import Session

from .. import zaman
from ..errors import BulunamadiHatasi, IsKuraliHatasi, YetkiHatasi
from ..model import Ceza, Kullanici, OduncKaydi, Odeme, Rol
from ..veri import depolar
from . import bildirim_service


def olustur(db: Session, kayit: OduncKaydi, gecikme_gunu: int) -> Ceza:
    ceza = Ceza(odunc_id=kayit.id, gecikme_gunu=gecikme_gunu, neden="GECIKME",
                tutar=Ceza.tutar_hesapla(gecikme_gunu, kayit.nusha.kitap.fiyat),
                olusturma_tarihi=zaman.bugun())
    db.add(ceza)
    db.flush()
    kayit.ceza = ceza
    bildirim_service.gonder(db, kayit.ogrenci_id,
                            f"'{kayit.baslik}' geç iade edildi. Ceza: {ceza.tutar:.2f} TL")
    return ceza


def olustur_kayip(db: Session, kayit: OduncKaydi, tutar: float) -> Ceza:
    ceza = Ceza(odunc_id=kayit.id, gecikme_gunu=0, neden="KAYIP", tutar=round(tutar, 2),
                olusturma_tarihi=zaman.bugun())
    db.add(ceza)
    db.flush()
    kayit.ceza = ceza
    return ceza


def toplam_borc(db: Session, ogrenci_id: int) -> float:
    return round(sum(c.kalan_borc for c in depolar.ogrenci_cezalari(db, ogrenci_id)), 2)


def borc_sorgula(db: Session, ogrenci_id: int) -> tuple[float, list[Ceza]]:
    cezalar = depolar.ogrenci_cezalari(db, ogrenci_id)
    return round(sum(c.kalan_borc for c in cezalar), 2), cezalar


def _getir(db: Session, ceza_id: int) -> Ceza:
    ceza = db.get(Ceza, ceza_id)
    if not ceza:
        raise BulunamadiHatasi("Ceza bulunamadı")
    return ceza


def ode(db: Session, ogrenci: Kullanici, ceza_id: int, tutar: float | None, yontem: str) -> Ceza:
    """Parça parça ödeme yapılabilir. Tutar verilmezse kalan borcun tamamı ödenir."""
    ceza = _getir(db, ceza_id)
    if ceza.odunc.ogrenci_id != ogrenci.id:
        raise YetkiHatasi("Bu ceza size ait değil")
    if yontem not in ("NAKIT", "KART"):
        raise IsKuraliHatasi("Ödeme yöntemi NAKIT veya KART olmalı")
    kalan = ceza.kalan_borc
    if kalan <= 0:
        raise IsKuraliHatasi("Bu cezanın borcu yok")
    tutar = kalan if tutar is None else round(tutar, 2)
    if tutar <= 0:
        raise IsKuraliHatasi("Ödeme tutarı sıfırdan büyük olmalı")
    if tutar > kalan:
        raise IsKuraliHatasi(f"Ödeme kalan borçtan ({kalan:.2f} TL) fazla olamaz")
    odeme = Odeme(ceza_id=ceza.id, tutar=tutar, tarih=zaman.simdi(), yontem=yontem)
    db.add(odeme)
    ceza.odemeler.append(odeme)
    db.flush()
    return ceza


def af(db: Session, yonetici: Kullanici, ceza_id: int) -> Ceza:
    if yonetici.rol != Rol.YONETICI:
        raise YetkiHatasi("Sadece yönetici ceza affedebilir")
    ceza = _getir(db, ceza_id)
    ceza.affedildi = True
    bildirim_service.gonder(db, ceza.odunc.ogrenci_id, f"{ceza.tutar:.2f} TL tutarındaki cezanız affedildi")
    db.flush()
    return ceza
