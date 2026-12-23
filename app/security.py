from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from . import config
from .errors import KimlikHatasi


def sifre_hashle(sifre: str) -> str:
    return bcrypt.hashpw(sifre.encode(), bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)).decode()


def sifre_dogrula(sifre: str, hash_: str) -> bool:
    try:
        return bcrypt.checkpw(sifre.encode(), hash_.encode())
    except ValueError:
        return False


def token_uret(kullanici_id: int, rol: str) -> str:
    bitis = datetime.now(timezone.utc) + timedelta(minutes=config.TOKEN_DAKIKA)
    return jwt.encode({"sub": str(kullanici_id), "rol": rol, "exp": bitis},
                      config.SECRET_KEY, algorithm="HS256")


def token_coz(token: str) -> dict:
    try:
        return jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise KimlikHatasi("Oturum geçersiz veya süresi dolmuş")
