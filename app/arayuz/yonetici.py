import csv
import io
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, Response, UploadFile
from sqlalchemy.orm import Session

from .. import zaman
from ..errors import BulunamadiHatasi, IsKuraliHatasi
from ..model import Ayar, Kullanici, Ogrenci, UyeDurum
from ..servis import ceza_service, kitap_service, odunc_service, rapor_service
from ..veri.database import get_db
from .deps import yonetici_gerekli
from .schemas import (ArkaplanCevap, CezaCevap, CezaYoneticiCevap, GecikmeRaporuCevap,
                      GecikmeRaporuOzetCevap, KitapCevap, KitapGuncelleIstek, KitapIstek,
                      KullaniciCevap, NushaEkleIstek, OduncYoneticiCevap, UyeDetayCevap)

router = APIRouter(prefix="/yonetici", tags=["Yönetici"])
KAPAKLAR_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "kapaklar"
MEDYA_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "medya"
MEDYA_DIR.mkdir(parents=True, exist_ok=True)


def _dosya_turu_kontrol(icerik: bytes) -> str:
    """Sihirli bayt (magic bytes) kontrolü. Yalnızca JPEG, PNG veya WEBP kabul edilir."""
    if icerik.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if icerik.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if icerik.startswith(b"RIFF") and len(icerik) >= 12 and icerik[8:12] == b"WEBP":
        return ".webp"
    raise IsKuraliHatasi("Geçersiz dosya formatı. Yalnızca JPEG, PNG veya WEBP kabul edilir")


def _video_turu_kontrol(icerik: bytes) -> str:
    """Video sihirli bayt kontrolü. MP4 (ftyp) veya WEBM (EBML) kabul edilir."""
    if len(icerik) >= 8 and (icerik[4:8] == b"ftyp" or b"ftyp" in icerik[:32]):
        return ".mp4"
    if icerik.startswith(b"\x1a\x45\xdf\xa3"):
        return ".webm"
    raise IsKuraliHatasi("Geçersiz video formatı. Yalnızca MP4 veya WEBM kabul edilir")


# ---- kitap yönetimi
@router.post("/kitaplar", response_model=KitapCevap, status_code=201)
def kitap_ekle(istek: KitapIstek, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    kitap = kitap_service.ekle(db, **istek.model_dump())
    db.commit()
    return kitap


@router.put("/kitaplar/{isbn}", response_model=KitapCevap)
def kitap_guncelle(isbn: str, istek: KitapGuncelleIstek, _: Kullanici = Depends(yonetici_gerekli),
                   db: Session = Depends(get_db)):
    kitap = kitap_service.guncelle(db, isbn, **istek.model_dump())
    db.commit()
    return kitap


@router.post("/kitaplar/{isbn}/kapak", response_model=KitapCevap)
async def kapak_yukle(isbn: str, dosya: UploadFile = File(...),
                      _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    kitap = kitap_service.getir(db, isbn)
    icerik = await dosya.read()
    if len(icerik) > 2 * 1024 * 1024:
        raise IsKuraliHatasi("Dosya boyutu 2 MB'tan büyük olamaz")
    if not icerik:
        raise IsKuraliHatasi("Dosya içeriği boş olamaz")

    uzanti = _dosya_turu_kontrol(icerik)
    KAPAKLAR_DIR.mkdir(parents=True, exist_ok=True)

    if kitap.kapak_dosya:
        eski_dosya = KAPAKLAR_DIR / kitap.kapak_dosya
        if eski_dosya.is_file():
            try:
                eski_dosya.unlink()
            except OSError:
                pass

    yeni_ad = f"{uuid.uuid4().hex}{uzanti}"
    hedef_yol = KAPAKLAR_DIR / yeni_ad
    hedef_yol.write_bytes(icerik)

    kitap.kapak_dosya = yeni_ad
    db.commit()
    return kitap


@router.delete("/kitaplar/{isbn}/kapak", response_model=KitapCevap)
def kapak_sil(isbn: str, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    kitap = kitap_service.getir(db, isbn)
    if kitap.kapak_dosya:
        eski_dosya = KAPAKLAR_DIR / kitap.kapak_dosya
        if eski_dosya.is_file():
            try:
                eski_dosya.unlink()
            except OSError:
                pass
        kitap.kapak_dosya = None
        db.commit()
    return kitap


@router.post("/kitaplar/{isbn}/nusha", response_model=KitapCevap)
def nusha_ekle(isbn: str, istek: NushaEkleIstek, _: Kullanici = Depends(yonetici_gerekli),
               db: Session = Depends(get_db)):
    kitap = kitap_service.nusha_ekle(db, isbn, istek.adet)
    db.commit()
    return kitap


@router.delete("/kitaplar/{isbn}", status_code=204)
def kitap_sil(isbn: str, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    kitap_service.sil(db, isbn)
    db.commit()


# ---- üye yönetimi
@router.get("/uyeler", response_model=list[KullaniciCevap])
def uyeler(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return rapor_service.uye_listele(db)


@router.get("/uyeler/{uye_id}", response_model=UyeDetayCevap)
def uye_detay(uye_id: int, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return rapor_service.uye_detay(db, uye_id)



def _uye_durum(db: Session, uye_id: int, durum: UyeDurum) -> Kullanici:
    uye = db.get(Ogrenci, uye_id)
    if not uye:
        raise BulunamadiHatasi("Üye bulunamadı")
    uye.durum = durum
    db.commit()
    return uye


@router.post("/uyeler/{uye_id}/blokla", response_model=KullaniciCevap)
def uye_blokla(uye_id: int, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return _uye_durum(db, uye_id, UyeDurum.BLOKLU)


@router.post("/uyeler/{uye_id}/aktif-et", response_model=KullaniciCevap)
def uye_aktif_et(uye_id: int, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return _uye_durum(db, uye_id, UyeDurum.AKTIF)


@router.post("/uyeler/{uye_id}/mezun-et", response_model=KullaniciCevap)
def uye_mezun_et(uye_id: int, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return _uye_durum(db, uye_id, UyeDurum.MEZUN)


# ---- ceza / kayıp
@router.get("/oduncler", response_model=list[OduncYoneticiCevap])
def aktif_oduncler(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return rapor_service.aktif_oduncler_listele(db)


@router.get("/cezalar", response_model=list[CezaYoneticiCevap])
def cezalar(sadece_borclu: bool = True, _: Kullanici = Depends(yonetici_gerekli),
            db: Session = Depends(get_db)):
    return rapor_service.cezalar_listele(db, sadece_borclu)


@router.post("/ceza/{ceza_id}/af", response_model=CezaCevap)
def ceza_af(ceza_id: int, yonetici: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    ceza = ceza_service.af(db, yonetici, ceza_id)
    db.commit()
    return ceza


@router.post("/odunc/{kayit_id}/kayip", response_model=CezaCevap)
def kayip_isaretle(kayit_id: int, yonetici: Kullanici = Depends(yonetici_gerekli),
                   db: Session = Depends(get_db)):
    ceza = odunc_service.kayip_isaretle(db, yonetici, kayit_id)
    db.commit()
    return ceza


# ---- raporlar
@router.get("/gecikme-raporu", response_model=GecikmeRaporuCevap)
def gecikme_raporu(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    rapor = rapor_service.gecikme_raporu_al(db)
    db.commit()
    return rapor


@router.post("/gecikme-raporu/olustur", response_model=GecikmeRaporuCevap, status_code=201)
def gecikme_raporu_olustur(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    rapor = rapor_service.gecikme_raporu_al(db)
    db.commit()
    return rapor


@router.get("/gecikme-raporlari", response_model=list[GecikmeRaporuOzetCevap])
def gecikme_raporlari_listele(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    raporlar = rapor_service.gecikme_raporlari_listele(db)
    return [
        GecikmeRaporuOzetCevap(
            id=r.id,
            olusturma_tarihi=r.olusturma_tarihi,
            toplam_ceza=r.toplam_ceza,
            kayit_sayisi=len(r.kayitlar)
        )
        for r in raporlar
    ]


@router.get("/gecikme-raporlari/{rapor_id}", response_model=GecikmeRaporuCevap)
def gecikme_raporu_detay(rapor_id: int, _: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return rapor_service.gecikme_raporu_getir(db, rapor_id)


@router.get("/gecikme-raporu/csv")
def gecikme_raporu_csv(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    rapor = rapor_service.gecikme_raporu_al(db)
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Odunc_ID", "Ogrenci_No", "Ogrenci_Adi", "Kitap", "Son_Teslim_Tarihi", "Gecikme_Gunu", "Tahmini_Ceza_TL"])
    for s in rapor.satirlar:
        writer.writerow([s["odunc_id"], s.get("ogrenci_no") or "", s["ogrenci_adi"], s["baslik"], s["son_teslim_tarihi"].isoformat(), s["gecikme_gunu"], s["tahmini_ceza"]])
    db.commit()
    tarih_str = zaman.bugun().isoformat()
    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=gecikme_raporu_{tarih_str}.csv"}
    )


# ---- sistem ayarları (arka plan videosu)
@router.post("/ayarlar/arkaplan-video", response_model=ArkaplanCevap)
async def arkaplan_video_yukle(dosya: UploadFile = File(...),
                                _: Kullanici = Depends(yonetici_gerekli),
                                db: Session = Depends(get_db)):
    icerik = await dosya.read()
    if len(icerik) > 40 * 1024 * 1024:
        raise IsKuraliHatasi("Video boyutu 40 MB'tan büyük olamaz")
    uzanti = _video_turu_kontrol(icerik)
    yeni_ad = f"{uuid.uuid4().hex}{uzanti}"
    hedef = MEDYA_DIR / yeni_ad

    # Eski videoyu sil
    eski_ayar = db.get(Ayar, "arkaplan_video")
    if eski_ayar and eski_ayar.deger:
        eski_dosya = MEDYA_DIR / eski_ayar.deger
        if eski_dosya.is_file():
            try:
                eski_dosya.unlink()
            except OSError:
                pass

    hedef.write_bytes(icerik)
    if not eski_ayar:
        eski_ayar = Ayar(anahtar="arkaplan_video", deger=yeni_ad)
        db.add(eski_ayar)
    else:
        eski_ayar.deger = yeni_ad
    db.commit()
    return ArkaplanCevap(video_url=f"/uploads/medya/{yeni_ad}")


@router.delete("/ayarlar/arkaplan-video")
def arkaplan_video_sil(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    eski_ayar = db.get(Ayar, "arkaplan_video")
    if eski_ayar and eski_ayar.deger:
        eski_dosya = MEDYA_DIR / eski_ayar.deger
        if eski_dosya.is_file():
            try:
                eski_dosya.unlink()
            except OSError:
                pass
        db.delete(eski_ayar)
        db.commit()
    return {"mesaj": "Varsayılan arka plana dönüldü"}



@router.get("/istatistik")
def istatistik(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    return rapor_service.istatistik_getir(db)


@router.post("/bildirimleri-uret")
def bildirimleri_uret(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    """Günlük görev: yaklaşan teslim hatırlatması + gecikme uyarısı. Zamanlayıcıdan da çağrılabilir."""
    sonuc = rapor_service.gunluk_bildirimleri_uret(db)
    db.commit()
    return sonuc


@router.get("/hareketler")
def hareketler(_: Kullanici = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    """Son ödünç/iade hareketleri (canlı akış + grafik)."""
    from ..veri import depolar as d
    kayitlar = d.son_hareketler(db, limit=30)
    return [{
        "id": k.id,
        "baslik": k.baslik,
        "ogrenci_adi": k.ogrenci_adi,
        "alis_tarihi": k.alis_tarihi.isoformat(),
        "iade_tarihi": k.iade_tarihi.isoformat() if k.iade_tarihi else None,
        "gecikme_gunu": k.gecikme_gunu,
        "kayip": k.kayip,
    } for k in kayitlar]
