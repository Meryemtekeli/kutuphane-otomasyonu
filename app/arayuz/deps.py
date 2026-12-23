from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .. import security
from ..errors import KimlikHatasi, YetkiHatasi
from ..model import Kullanici, Rol, UyeDurum
from ..veri.database import get_db

_bearer = HTTPBearer(auto_error=False)


def aktif_kullanici(kimlik: HTTPAuthorizationCredentials | None = Depends(_bearer),
                    db: Session = Depends(get_db)) -> Kullanici:
    if kimlik is None:
        raise KimlikHatasi("Giriş yapmanız gerekiyor")
    veri = security.token_coz(kimlik.credentials)
    kullanici = db.get(Kullanici, int(veri["sub"]))
    if kullanici is None:
        raise KimlikHatasi("Kullanıcı bulunamadı")
    if kullanici.durum == UyeDurum.BLOKLU:
        raise YetkiHatasi("Hesabınız bloklanmış")
    return kullanici


def ogrenci_gerekli(kullanici: Kullanici = Depends(aktif_kullanici)) -> Kullanici:
    if kullanici.rol != Rol.OGRENCI:
        raise YetkiHatasi("Bu işlem sadece öğrenciler içindir")
    return kullanici


def yonetici_gerekli(kullanici: Kullanici = Depends(aktif_kullanici)) -> Kullanici:
    if kullanici.rol != Rol.YONETICI:
        raise YetkiHatasi("Bu işlem sadece yöneticiler içindir")
    return kullanici
