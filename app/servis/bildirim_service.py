from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .. import zaman
from ..errors import BulunamadiHatasi
from ..model import Bildirim, Kullanici


def gonder(db: Session, kullanici_id: int, mesaj: str) -> Bildirim:
    b = Bildirim(kullanici_id=kullanici_id, mesaj=mesaj, tarih=zaman.simdi(), okundu=False)
    db.add(b)
    return b


def listele(db: Session, kullanici: Kullanici) -> list[Bildirim]:
    return list(db.scalars(select(Bildirim).where(Bildirim.kullanici_id == kullanici.id)
                           .order_by(desc(Bildirim.id))))


def okundu_isaretle(db: Session, kullanici: Kullanici, bildirim_id: int) -> Bildirim:
    b = db.get(Bildirim, bildirim_id)
    if not b or b.kullanici_id != kullanici.id:
        raise BulunamadiHatasi("Bildirim bulunamadı")
    b.okundu = True
    return b


def tumunu_okundu_isaretle(db: Session, kullanici: Kullanici) -> int:
    sayi = 0
    for b in db.scalars(select(Bildirim).where(Bildirim.kullanici_id == kullanici.id, Bildirim.okundu.is_(False))):
        b.okundu = True
        sayi += 1
    return sayi

