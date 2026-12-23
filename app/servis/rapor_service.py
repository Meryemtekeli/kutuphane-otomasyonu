from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config, zaman
from ..model import (Ceza, GecikmeRaporu, Bildirim, Kitap, Nusha, NushaDurum, OduncKaydi, Ogrenci,
                     Kullanici)
from ..veri import depolar
from . import bildirim_service


from ..errors import BulunamadiHatasi


def gecikme_raporu_al(db: Session) -> GecikmeRaporu:
    bugun = zaman.bugun()
    rapor = GecikmeRaporu(olusturma_tarihi=bugun, toplam_ceza=0.0)
    rapor.kayitlar = depolar.gecikmis_oduncler(db, bugun)
    rapor.toplam_ceza = rapor.toplam_ceza_hesapla()
    db.add(rapor)
    db.flush()
    return rapor


def gecikme_raporlari_listele(db: Session) -> list[GecikmeRaporu]:
    return list(db.scalars(select(GecikmeRaporu).order_by(GecikmeRaporu.id.desc())))


def gecikme_raporu_getir(db: Session, rapor_id: int) -> GecikmeRaporu:
    rapor = db.get(GecikmeRaporu, rapor_id)
    if not rapor:
        raise BulunamadiHatasi("Gecikme raporu bulunamadı")
    return rapor


def istatistik_getir(db: Session) -> dict:
    bugun = zaman.bugun()
    return {
        "kitap_cesidi": depolar.sayim(db, Kitap, Kitap.aktif.is_(True)),
        "toplam_nusha": depolar.sayim(db, Nusha, Nusha.durum != NushaDurum.KAYIP),
        "mevcut_nusha": depolar.sayim(db, Nusha, Nusha.durum == NushaDurum.MEVCUT),
        "aktif_odunc": depolar.sayim(db, OduncKaydi, OduncKaydi.iade_tarihi.is_(None)),
        "gecikmis_odunc": len(depolar.gecikmis_oduncler(db, bugun)),
        "aktif_uye": depolar.aktif_uye_sayisi(db),
        "toplam_ceza_geliri": depolar.toplam_odeme(db),
        "en_cok_okunanlar": [{"baslik": b, "odunc_sayisi": a} for b, a in depolar.en_cok_odunc_alinanlar(db)],
    }


def _bugun_gonderildi_mi(db: Session, kullanici_id: int, mesaj: str) -> bool:
    bugun = zaman.bugun()
    son = db.scalars(select(Bildirim).where(Bildirim.kullanici_id == kullanici_id, Bildirim.mesaj == mesaj))
    return any(b.tarih.date() == bugun for b in son)


def gunluk_bildirimleri_uret(db: Session) -> dict:
    """Her gün çalıştırılacak görev: yaklaşan teslimler için hatırlatma, gecikenler için uyarı.
    Aynı gün aynı mesaj iki kez gönderilmez."""
    bugun = zaman.bugun()
    hatirlatma = uyari = 0
    for k in depolar.yaklasan_oduncler(db, bugun, bugun + timedelta(days=config.HATIRLATMA_GUN)):
        mesaj = f"'{k.baslik}' için son teslim {k.son_teslim_tarihi:%d.%m.%Y}, yaklaşıyor"
        if not _bugun_gonderildi_mi(db, k.ogrenci_id, mesaj):
            bildirim_service.gonder(db, k.ogrenci_id, mesaj)
            hatirlatma += 1
    for k in depolar.gecikmis_oduncler(db, bugun):
        mesaj = (f"'{k.baslik}' {k.gecikme_gunu_hesapla(bugun)} gündür gecikmiş. "
                 f"Lütfen iade edin, ceza işliyor")
        if not _bugun_gonderildi_mi(db, k.ogrenci_id, mesaj):
            bildirim_service.gonder(db, k.ogrenci_id, mesaj)
            uyari += 1
    db.flush()
    return {"hatirlatma": hatirlatma, "gecikme_uyarisi": uyari}


def uye_listele(db: Session) -> list[Kullanici]:
    return list(db.scalars(select(Ogrenci).order_by(Ogrenci.ad_soyad)))


def aktif_oduncler_listele(db: Session) -> list[OduncKaydi]:
    """İade edilmemiş tüm ödünçler, son teslimi en yakın olan üstte."""
    return list(db.scalars(select(OduncKaydi).where(OduncKaydi.iade_tarihi.is_(None))
                           .order_by(OduncKaydi.son_teslim_tarihi, OduncKaydi.id)))


def cezalar_listele(db: Session, sadece_borclu: bool = True) -> list[Ceza]:
    cezalar = list(db.scalars(select(Ceza).order_by(Ceza.id.desc())))
    return [c for c in cezalar if c.kalan_borc > 0] if sadece_borclu else cezalar


def uye_detay(db: Session, uye_id: int) -> dict:
    uye = db.get(Ogrenci, uye_id)
    if not uye:
        from ..errors import BulunamadiHatasi
        raise BulunamadiHatasi("Üye bulunamadı")
    oduncler = depolar.aktif_oduncler(db, uye.id)
    cezalar = depolar.ogrenci_cezalari(db, uye.id)
    toplam_borc = sum(c.kalan_borc for c in cezalar if c.kalan_borc > 0)
    return {
        "uye": uye,
        "aktif_oduncler": oduncler,
        "cezalar": cezalar,
        "toplam_borc": round(toplam_borc, 2),
    }

