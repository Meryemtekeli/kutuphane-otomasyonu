from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..model import Kullanici, Rezervasyon, RezDurum
from ..servis import bildirim_service, ceza_service, odunc_service
from ..veri import depolar
from ..veri.database import get_db
from .deps import aktif_kullanici, ogrenci_gerekli
from .schemas import (BildirimCevap, BorcCevap, CezaCevap, IadeCevap, OdemeIstek, OduncCevap, OduncIstek,
                      RezervasyonCevap, RezervasyonIstek)

router = APIRouter(tags=["Öğrenci işlemleri"])


# ---- ödünç / iade
@router.post("/odunc", response_model=OduncCevap, status_code=201)
def odunc_al(istek: OduncIstek, ogrenci: Kullanici = Depends(ogrenci_gerekli), db: Session = Depends(get_db)):
    kayit = odunc_service.odunc_ver(db, ogrenci, istek.isbn)
    db.commit()
    return kayit


@router.get("/odunc/aktif", response_model=list[OduncCevap])
def aktif_oduncler(ogrenci: Kullanici = Depends(ogrenci_gerekli), db: Session = Depends(get_db)):
    return depolar.aktif_oduncler(db, ogrenci.id)


@router.get("/odunc/gecmis", response_model=list[OduncCevap])
def odunc_gecmisi(ogrenci: Kullanici = Depends(ogrenci_gerekli), db: Session = Depends(get_db)):
    return depolar.odunc_gecmisi(db, ogrenci.id)


@router.post("/odunc/{kayit_id}/iade", response_model=IadeCevap)
def iade_et(kayit_id: int, kullanici: Kullanici = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    kayit, ceza = odunc_service.iade_et(db, kullanici, kayit_id)
    db.commit()
    return IadeCevap(odunc=OduncCevap.model_validate(kayit),
                     ceza=CezaCevap.model_validate(ceza) if ceza else None)


@router.post("/odunc/{kayit_id}/uzat", response_model=OduncCevap)
def sure_uzat(kayit_id: int, ogrenci: Kullanici = Depends(ogrenci_gerekli), db: Session = Depends(get_db)):
    kayit = odunc_service.sure_uzat(db, ogrenci, kayit_id)
    db.commit()
    return kayit


# ---- borç
@router.get("/borc", response_model=BorcCevap)
def borc(ogrenci: Kullanici = Depends(ogrenci_gerekli), db: Session = Depends(get_db)):
    toplam, cezalar = ceza_service.borc_sorgula(db, ogrenci.id)
    return BorcCevap(toplam_borc=toplam, cezalar=[CezaCevap.model_validate(c) for c in cezalar])


@router.post("/ceza/{ceza_id}/ode", response_model=CezaCevap)
def borc_ode(ceza_id: int, istek: OdemeIstek, ogrenci: Kullanici = Depends(ogrenci_gerekli),
             db: Session = Depends(get_db)):
    ceza = ceza_service.ode(db, ogrenci, ceza_id, istek.tutar, istek.yontem)
    db.commit()
    return ceza


# ---- rezervasyon
def _rezervasyon_cevap(db: Session, r: Rezervasyon) -> RezervasyonCevap:
    sira = None
    if r.durum == RezDurum.BEKLIYOR:
        bekleyenler = depolar.bekleyen_rezervasyonlar(db, r.kitap_id)
        for idx, b in enumerate(bekleyenler, start=1):
            if b.id == r.id:
                sira = idx
                break
    elif r.durum == RezDurum.HAZIR:
        sira = 1
    return RezervasyonCevap(
        id=r.id,
        isbn=r.isbn,
        baslik=r.baslik,
        durum=r.durum.value,
        tarih=r.tarih,
        hazir_tarihi=r.hazir_tarihi,
        sira=sira,
        kapak_url=r.kapak_url,
    )


@router.post("/rezervasyon", response_model=RezervasyonCevap, status_code=201)
def rezervasyon_yap(istek: RezervasyonIstek, ogrenci: Kullanici = Depends(ogrenci_gerekli),
                    db: Session = Depends(get_db)):
    rez = odunc_service.rezervasyon_olustur(db, ogrenci, istek.isbn)
    db.commit()
    return _rezervasyon_cevap(db, rez)


@router.get("/rezervasyon", response_model=list[RezervasyonCevap])
def rezervasyonlarim(ogrenci: Kullanici = Depends(ogrenci_gerekli), db: Session = Depends(get_db)):
    rezler = depolar.ogrenci_rezervasyonlari(db, ogrenci.id)
    # 48 saati dolanları güncellemek için kuyruğu işlet
    for kid in {r.kitap_id for r in rezler}:
        odunc_service.kuyrugu_isle(db, kid)
    db.commit()
    taze_rezler = depolar.ogrenci_rezervasyonlari(db, ogrenci.id)
    return [_rezervasyon_cevap(db, r) for r in taze_rezler]


@router.delete("/rezervasyon/{rezervasyon_id}", response_model=RezervasyonCevap)
def rezervasyon_iptal(rezervasyon_id: int, ogrenci: Kullanici = Depends(ogrenci_gerekli),
                      db: Session = Depends(get_db)):
    rez = odunc_service.rezervasyon_iptal(db, ogrenci, rezervasyon_id)
    db.commit()
    return _rezervasyon_cevap(db, rez)


# ---- bildirim
@router.get("/bildirimler", response_model=list[BildirimCevap])
def bildirimler(kullanici: Kullanici = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    return bildirim_service.listele(db, kullanici)


@router.post("/bildirimler/{bildirim_id}/okundu", response_model=BildirimCevap)
def okundu(bildirim_id: int, kullanici: Kullanici = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    b = bildirim_service.okundu_isaretle(db, kullanici, bildirim_id)
    db.commit()
    return b


@router.post("/bildirimler/tumunu-oku")
def tumunu_oku(kullanici: Kullanici = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    adet = bildirim_service.tumunu_okundu_isaretle(db, kullanici)
    db.commit()
    return {"okunan_adet": adet}

