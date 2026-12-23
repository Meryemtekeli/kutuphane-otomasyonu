"""Ödünç alma / iade / süre uzatma / rezervasyon iş kuralları."""
from datetime import timedelta

from sqlalchemy.orm import Session

from .. import config, zaman
from ..errors import BulunamadiHatasi, IsKuraliHatasi, YetkiHatasi
from ..model import (Ceza, Kitap, Kullanici, NushaDurum, OduncKaydi, Rezervasyon, RezDurum, Rol, UyeDurum)
from ..veri import depolar
from . import bildirim_service, ceza_service


# ------------------------------------------------------------------ rezervasyon kuyruğu
def kuyrugu_isle(db: Session, kitap_id: int) -> None:
    """1) 48 saati dolan hazır rezervasyonları düşürür, nüshayı serbest bırakır.
       2) Müsait nüshaları sıradaki bekleyenlere atar ve bildirim gönderir."""
    simdi = zaman.simdi()
    kitap = db.get(Kitap, kitap_id)
    if not kitap:
        return
    for rez in depolar.hazir_rezervasyonlar(db, kitap_id):
        if rez.hazir_tarihi and simdi - rez.hazir_tarihi > timedelta(hours=config.REZERVASYON_SAATI):
            nusha = next((n for n in kitap.nushalar if n.id == rez.nusha_id), None)
            if nusha and nusha.durum == NushaDurum.REZERVE:
                nusha.durum = NushaDurum.MEVCUT
            rez.durum = RezDurum.SURESI_DOLDU
            rez.nusha_id = None
            bildirim_service.gonder(db, rez.ogrenci_id,
                                    f"'{kitap.baslik}' için ayrılan süre doldu, rezervasyonunuz düştü")
    while True:
        nusha = next((n for n in kitap.nushalar if n.durum == NushaDurum.MEVCUT), None)
        bekleyenler = depolar.bekleyen_rezervasyonlar(db, kitap_id)
        if not nusha or not bekleyenler:
            break
        rez = bekleyenler[0]
        nusha.durum = NushaDurum.REZERVE
        rez.durum = RezDurum.HAZIR
        rez.nusha_id = nusha.id
        rez.hazir_tarihi = simdi
        bildirim_service.gonder(db, rez.ogrenci_id,
                                f"'{kitap.baslik}' sizin için ayrıldı. {config.REZERVASYON_SAATI} saat içinde alın")
        db.flush()
    db.flush()


def rezervasyon_olustur(db: Session, ogrenci: Kullanici, isbn: str) -> Rezervasyon:
    kitap = depolar.kitap_by_isbn(db, isbn)
    if not kitap:
        raise BulunamadiHatasi("Kitap bulunamadı")
    kuyrugu_isle(db, kitap.id)
    if ogrenci.durum != UyeDurum.AKTIF:
        raise IsKuraliHatasi("Hesabınız aktif değil")
    borc = ceza_service.toplam_borc(db, ogrenci.id)
    if borc > 0:
        raise IsKuraliHatasi(f"Ödenmemiş {borc:.2f} TL ceza borcunuz bulunmaktadır, rezervasyon yapamazsınız")
    if kitap.musait_mi():
        raise IsKuraliHatasi("Kitap şu an müsait, rezervasyon yerine doğrudan ödünç alabilirsiniz")
    if depolar.ayni_kitap_oduncte_mi(db, ogrenci.id, kitap.id):
        raise IsKuraliHatasi("Bu kitap zaten sizde")
    if depolar.aktif_rezervasyon(db, ogrenci.id, kitap.id):
        raise IsKuraliHatasi("Bu kitap için zaten açık rezervasyonunuz var")
    rez = Rezervasyon(ogrenci_id=ogrenci.id, kitap_id=kitap.id, durum=RezDurum.BEKLIYOR, tarih=zaman.simdi())
    db.add(rez)
    db.flush()
    return rez


def rezervasyon_iptal(db: Session, ogrenci: Kullanici, rezervasyon_id: int) -> Rezervasyon:
    rez = db.get(Rezervasyon, rezervasyon_id)
    if not rez:
        raise BulunamadiHatasi("Rezervasyon bulunamadı")
    if rez.ogrenci_id != ogrenci.id:
        raise YetkiHatasi("Bu rezervasyon size ait değil")
    if rez.durum not in (RezDurum.BEKLIYOR, RezDurum.HAZIR):
        raise IsKuraliHatasi("Bu rezervasyon zaten kapanmış")
    if rez.durum == RezDurum.HAZIR:
        nusha = next((n for n in rez.kitap.nushalar if n.id == rez.nusha_id), None)
        if nusha and nusha.durum == NushaDurum.REZERVE:
            nusha.durum = NushaDurum.MEVCUT
        rez.nusha_id = None
    rez.durum = RezDurum.IPTAL
    db.flush()
    kuyrugu_isle(db, rez.kitap_id)
    return rez


# ------------------------------------------------------------------ ödünç / iade
def odunc_ver(db: Session, ogrenci: Kullanici, isbn: str) -> OduncKaydi:
    kitap = depolar.kitap_by_isbn(db, isbn)
    if not kitap:
        raise BulunamadiHatasi("Kitap bulunamadı")
    kuyrugu_isle(db, kitap.id)

    if ogrenci.rol != Rol.OGRENCI:
        raise YetkiHatasi("Sadece öğrenciler ödünç alabilir")
    if ogrenci.durum != UyeDurum.AKTIF:
        raise IsKuraliHatasi(f"Hesap durumunuz {ogrenci.durum.value}, ödünç alamazsınız")
    borc = ceza_service.toplam_borc(db, ogrenci.id)
    if borc > 0:
        raise IsKuraliHatasi(f"Ödenmemiş {borc:.2f} TL borcunuz var, önce borcu ödeyin")
    if depolar.aktif_odunc_sayisi(db, ogrenci.id) >= config.MAX_KITAP:
        raise IsKuraliHatasi(f"Aynı anda en fazla {config.MAX_KITAP} kitap ödünç alabilirsiniz")
    if depolar.ayni_kitap_oduncte_mi(db, ogrenci.id, kitap.id):
        raise IsKuraliHatasi("Bu kitap zaten sizde")

    hazir = depolar.aktif_rezervasyon(db, ogrenci.id, kitap.id)
    if hazir and hazir.durum == RezDurum.HAZIR:
        nusha = next(n for n in kitap.nushalar if n.id == hazir.nusha_id)
        hazir.durum = RezDurum.ALINDI
    else:
        nusha = depolar.musait_nusha(db, kitap.id)
        if not nusha:
            raise IsKuraliHatasi("Kitap stokta yok. Rezervasyon yaptırabilirsiniz")

    nusha.durum = NushaDurum.ODUNCTE
    bugun = zaman.bugun()
    kayit = OduncKaydi(ogrenci_id=ogrenci.id, nusha_id=nusha.id, alis_tarihi=bugun,
                       son_teslim_tarihi=bugun + timedelta(days=config.ODUNC_SURESI_GUN))
    db.add(kayit)
    db.flush()
    bildirim_service.gonder(db, ogrenci.id,
                            f"'{kitap.baslik}' ödünç alındı. Son teslim: {kayit.son_teslim_tarihi:%d.%m.%Y}")
    return kayit


def _kayit_getir(db: Session, kullanici: Kullanici, kayit_id: int) -> OduncKaydi:
    kayit = db.get(OduncKaydi, kayit_id)
    if not kayit:
        raise BulunamadiHatasi("Ödünç kaydı bulunamadı")
    if kullanici.rol == Rol.OGRENCI and kayit.ogrenci_id != kullanici.id:
        raise YetkiHatasi("Bu kayıt size ait değil")
    return kayit


def iade_et(db: Session, kullanici: Kullanici, kayit_id: int) -> tuple[OduncKaydi, Ceza | None]:
    kayit = _kayit_getir(db, kullanici, kayit_id)
    if kayit.iade_tarihi is not None:
        raise IsKuraliHatasi("Bu kitap zaten iade edilmiş")
    bugun = zaman.bugun()
    kayit.iade_tarihi = bugun
    kayit.nusha.durum = NushaDurum.MEVCUT
    gun = kayit.gecikme_gunu_hesapla(bugun)
    ceza = ceza_service.olustur(db, kayit, gun) if gun > 0 else None
    db.flush()
    kuyrugu_isle(db, kayit.nusha.kitap_id)
    return kayit, ceza


def sure_uzat(db: Session, ogrenci: Kullanici, kayit_id: int) -> OduncKaydi:
    kayit = _kayit_getir(db, ogrenci, kayit_id)
    if kayit.iade_tarihi is not None:
        raise IsKuraliHatasi("Bu kitap zaten iade edilmiş")
    if kayit.uzatildi:
        raise IsKuraliHatasi("Süre sadece bir kez uzatılabilir")
    if kayit.gecikmis_mi():
        raise IsKuraliHatasi("Gecikmiş kitabın süresi uzatılamaz")
    if depolar.bekleyen_rezervasyonlar(db, kayit.nusha.kitap_id):
        raise IsKuraliHatasi("Bu kitap için bekleyen rezervasyon var, süre uzatılamaz")
    kayit.son_teslim_tarihi += timedelta(days=config.UZATMA_GUN)
    kayit.uzatildi = True
    db.flush()
    return kayit


def kayip_isaretle(db: Session, yonetici: Kullanici, kayit_id: int) -> Ceza:
    """Kayıp kitap: nüsha KAYIP olur, ceza = kitap bedeli + işlem ücreti."""
    if yonetici.rol != Rol.YONETICI:
        raise YetkiHatasi("Sadece yönetici kayıp işlemi yapabilir")
    kayit = _kayit_getir(db, yonetici, kayit_id)
    if kayit.iade_tarihi is not None:
        raise IsKuraliHatasi("Bu kayıt zaten kapalı")
    kayit.iade_tarihi = zaman.bugun()
    kayit.kayip = True
    kayit.nusha.durum = NushaDurum.KAYIP
    ceza = ceza_service.olustur_kayip(db, kayit, kayit.nusha.kitap.fiyat + config.KAYIP_ISLEM_UCRETI)
    bildirim_service.gonder(db, kayit.ogrenci_id,
                            f"'{kayit.baslik}' kayıp olarak işlendi. Bedel: {ceza.tutar:.2f} TL")
    return ceza
