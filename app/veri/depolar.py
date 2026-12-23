"""Veri erişim fonksiyonları (repository). Servisler sorguları buradan çağırır."""
from datetime import date

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from ..model import (Ceza, Kitap, Kullanici, Nusha, NushaDurum, OduncKaydi, Odeme,
                     Rezervasyon, RezDurum, Rol, UyeDurum)


def kullanici_by_email(db: Session, email: str) -> Kullanici | None:
    return db.scalar(select(Kullanici).where(Kullanici.email == email.lower()))


def kullanici_by_ogrenci_no(db: Session, ogrenci_no: str) -> Kullanici | None:
    return db.scalar(select(Kullanici).where(Kullanici.ogrenci_no == ogrenci_no))


def kitap_by_isbn(db: Session, isbn: str, sadece_aktif: bool = True) -> Kitap | None:
    q = select(Kitap).where(Kitap.isbn == isbn)
    if sadece_aktif:
        q = q.where(Kitap.aktif.is_(True))
    return db.scalar(q)


def musait_nusha(db: Session, kitap_id: int) -> Nusha | None:
    return db.scalar(select(Nusha).where(Nusha.kitap_id == kitap_id, Nusha.durum == NushaDurum.MEVCUT)
                     .order_by(Nusha.id))


def nusha_sayisi(db: Session, kitap_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Nusha).where(Nusha.kitap_id == kitap_id)) or 0


def aktif_odunc_sayisi(db: Session, ogrenci_id: int) -> int:
    return db.scalar(select(func.count()).select_from(OduncKaydi)
                     .where(OduncKaydi.ogrenci_id == ogrenci_id, OduncKaydi.iade_tarihi.is_(None))) or 0


def aktif_oduncler(db: Session, ogrenci_id: int) -> list[OduncKaydi]:
    return list(db.scalars(select(OduncKaydi)
                           .where(OduncKaydi.ogrenci_id == ogrenci_id, OduncKaydi.iade_tarihi.is_(None))
                           .order_by(OduncKaydi.id)))


def odunc_gecmisi(db: Session, ogrenci_id: int) -> list[OduncKaydi]:
    return list(db.scalars(select(OduncKaydi).where(OduncKaydi.ogrenci_id == ogrenci_id)
                           .order_by(desc(OduncKaydi.id))))


def ayni_kitap_oduncte_mi(db: Session, ogrenci_id: int, kitap_id: int) -> bool:
    return db.scalar(select(OduncKaydi.id).join(Nusha, Nusha.id == OduncKaydi.nusha_id)
                     .where(OduncKaydi.ogrenci_id == ogrenci_id, Nusha.kitap_id == kitap_id,
                            OduncKaydi.iade_tarihi.is_(None)).limit(1)) is not None


def kitabin_aktif_odunc_sayisi(db: Session, kitap_id: int) -> int:
    return db.scalar(select(func.count()).select_from(OduncKaydi)
                     .join(Nusha, Nusha.id == OduncKaydi.nusha_id)
                     .where(Nusha.kitap_id == kitap_id, OduncKaydi.iade_tarihi.is_(None))) or 0


def ogrenci_cezalari(db: Session, ogrenci_id: int) -> list[Ceza]:
    return list(db.scalars(select(Ceza).join(OduncKaydi, OduncKaydi.id == Ceza.odunc_id)
                           .where(OduncKaydi.ogrenci_id == ogrenci_id).order_by(desc(Ceza.id))))


def gecikmis_oduncler(db: Session, bugun: date) -> list[OduncKaydi]:
    return list(db.scalars(select(OduncKaydi)
                           .where(OduncKaydi.iade_tarihi.is_(None), OduncKaydi.son_teslim_tarihi < bugun)
                           .order_by(OduncKaydi.son_teslim_tarihi)))


def yaklasan_oduncler(db: Session, bugun: date, son: date) -> list[OduncKaydi]:
    return list(db.scalars(select(OduncKaydi)
                           .where(OduncKaydi.iade_tarihi.is_(None),
                                  OduncKaydi.son_teslim_tarihi >= bugun,
                                  OduncKaydi.son_teslim_tarihi <= son)))


def bekleyen_rezervasyonlar(db: Session, kitap_id: int) -> list[Rezervasyon]:
    return list(db.scalars(select(Rezervasyon)
                           .where(Rezervasyon.kitap_id == kitap_id, Rezervasyon.durum == RezDurum.BEKLIYOR)
                           .order_by(Rezervasyon.tarih, Rezervasyon.id)))


def hazir_rezervasyonlar(db: Session, kitap_id: int) -> list[Rezervasyon]:
    return list(db.scalars(select(Rezervasyon)
                           .where(Rezervasyon.kitap_id == kitap_id, Rezervasyon.durum == RezDurum.HAZIR)))


def aktif_rezervasyon(db: Session, ogrenci_id: int, kitap_id: int) -> Rezervasyon | None:
    return db.scalar(select(Rezervasyon)
                     .where(Rezervasyon.ogrenci_id == ogrenci_id, Rezervasyon.kitap_id == kitap_id,
                            Rezervasyon.durum.in_([RezDurum.BEKLIYOR, RezDurum.HAZIR])))


def ogrenci_rezervasyonlari(db: Session, ogrenci_id: int) -> list[Rezervasyon]:
    return list(db.scalars(select(Rezervasyon).where(Rezervasyon.ogrenci_id == ogrenci_id)
                           .order_by(desc(Rezervasyon.id))))


def en_cok_odunc_alinanlar(db: Session, limit: int = 5) -> list[tuple[str, int]]:
    adet = func.count(OduncKaydi.id)
    satirlar = db.execute(select(Kitap.baslik, adet)
                          .join(Nusha, Nusha.kitap_id == Kitap.id)
                          .join(OduncKaydi, OduncKaydi.nusha_id == Nusha.id)
                          .group_by(Kitap.id).order_by(desc(adet)).limit(limit)).all()
    return [(b, a) for b, a in satirlar]


def sayim(db: Session, model, *kosullar) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*kosullar)) or 0


def toplam_odeme(db: Session) -> float:
    return round(db.scalar(select(func.coalesce(func.sum(Odeme.tutar), 0.0))) or 0.0, 2)


def aktif_uye_sayisi(db: Session) -> int:
    return sayim(db, Kullanici, Kullanici.rol == Rol.OGRENCI, Kullanici.durum == UyeDurum.AKTIF)


def son_hareketler(db: Session, limit: int = 20) -> list[OduncKaydi]:
    """Canlı akış ve grafik için son ödünç/iade hareketleri."""
    return list(db.scalars(
        select(OduncKaydi).order_by(desc(OduncKaydi.id)).limit(limit)
    ))
