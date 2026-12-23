from datetime import timedelta

from sqlalchemy.orm import Session

from .. import config, security, zaman
from ..errors import IsKuraliHatasi, KimlikHatasi, YetkiHatasi
from ..model import Kullanici, Ogrenci, UyeDurum, Yonetici
from ..veri import depolar


def kayit(db: Session, ad_soyad: str, email: str, sifre: str, ogrenci_no: str,
          bolum: str | None = None) -> Ogrenci:
    if depolar.kullanici_by_email(db, email):
        raise IsKuraliHatasi("Bu e-posta ile zaten bir hesap var")
    if depolar.kullanici_by_ogrenci_no(db, ogrenci_no):
        raise IsKuraliHatasi("Bu öğrenci numarası zaten kayıtlı")
    ogrenci = Ogrenci(ad_soyad=ad_soyad.strip(), email=email.lower(), sifre_hash=security.sifre_hashle(sifre),
                      ogrenci_no=ogrenci_no, bolum=bolum, durum=UyeDurum.AKTIF)
    db.add(ogrenci)
    db.flush()
    return ogrenci


def yonetici_olustur(db: Session, ad_soyad: str, email: str, sifre: str, sicil_no: str) -> Yonetici:
    y = Yonetici(ad_soyad=ad_soyad, email=email.lower(), sifre_hash=security.sifre_hashle(sifre),
                 sicil_no=sicil_no, durum=UyeDurum.AKTIF)
    db.add(y)
    db.flush()
    return y


def giris(db: Session, email: str, sifre: str) -> str:
    """Başarılıysa JWT döner. 5 hatalı denemede hesap 15 dakika kilitlenir."""
    kullanici = depolar.kullanici_by_email(db, email)
    if not kullanici:
        raise KimlikHatasi("E-posta veya şifre hatalı")
    simdi = zaman.simdi()
    if kullanici.kilit_bitis and kullanici.kilit_bitis > simdi:
        kalan_dk = max(1, int((kullanici.kilit_bitis - simdi).total_seconds() / 60))
        raise KimlikHatasi(f"Çok fazla hatalı deneme. Hesap geçici olarak kilitli, {kalan_dk} dakika sonra tekrar deneyin")

    if not security.sifre_dogrula(sifre, kullanici.sifre_hash):
        kullanici.basarisiz_giris += 1
        if kullanici.basarisiz_giris >= config.MAX_BASARISIZ_GIRIS:
            kullanici.kilit_bitis = simdi + timedelta(minutes=config.KILIT_DAKIKA)
            kullanici.basarisiz_giris = 0
        db.commit()   # hata durumunda da sayaç kaydedilmeli
        raise KimlikHatasi("E-posta veya şifre hatalı")
    if kullanici.durum == UyeDurum.BLOKLU:
        raise YetkiHatasi("Hesabınız bloklanmış, yönetici ile iletişime geçin")
    kullanici.basarisiz_giris = 0
    kullanici.kilit_bitis = None
    db.flush()
    return security.token_uret(kullanici.id, kullanici.rol.value)


def sifre_degistir(db: Session, kullanici: Kullanici, eski: str, yeni: str) -> None:
    if not security.sifre_dogrula(eski, kullanici.sifre_hash):
        raise KimlikHatasi("Eski şifre hatalı")
    kullanici.sifre_hash = security.sifre_hashle(yeni)
    db.flush()
