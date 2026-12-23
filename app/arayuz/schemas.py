from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class _Cevap(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- kimlik
class KayitIstek(BaseModel):
    ad_soyad: str = Field(min_length=2, max_length=120)
    email: EmailStr
    sifre: str = Field(min_length=8, max_length=72)
    ogrenci_no: str = Field(min_length=3, max_length=20)
    bolum: str | None = None


class GirisIstek(BaseModel):
    email: EmailStr
    sifre: str


class TokenCevap(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SifreDegistirIstek(BaseModel):
    eski: str
    yeni: str = Field(min_length=8, max_length=72)


class KullaniciCevap(_Cevap):
    id: int
    ad_soyad: str
    email: str
    rol: str
    durum: str
    ogrenci_no: str | None = None
    bolum: str | None = None
    sicil_no: str | None = None


# ---- kitap
class KitapIstek(BaseModel):
    isbn: str = Field(min_length=5, max_length=20)
    baslik: str = Field(min_length=1, max_length=200)
    yazar: str = Field(min_length=1, max_length=150)
    kategori: str = Field(min_length=1, max_length=80)
    yayinevi: str | None = None
    fiyat: float = Field(default=100.0, gt=0)
    adet: int = Field(default=1, ge=1, le=500)
    kapak_dosya: str | None = None


class KitapGuncelleIstek(BaseModel):
    baslik: str | None = None
    yazar: str | None = None
    kategori: str | None = None
    yayinevi: str | None = None
    fiyat: float | None = Field(default=None, gt=0)
    kapak_dosya: str | None = None


class NushaEkleIstek(BaseModel):
    adet: int = Field(ge=1, le=500)


class KitapCevap(_Cevap):
    isbn: str
    baslik: str
    yazar: str
    kategori: str
    yayinevi: str | None = None
    fiyat: float
    toplam_adet: int
    mevcut_adet: int
    musait: bool
    kapak_dosya: str | None = None
    kapak_url: str | None = None


class NushaDetayCevap(BaseModel):
    id: int
    barkod: str
    durum: str


class KitapDetayCevap(KitapCevap):
    nushalar: list[NushaDetayCevap] = []
    bekleyen_rezervasyon_sayisi: int = 0



# ---- ödünç / ceza
class OduncIstek(BaseModel):
    isbn: str


class OduncCevap(_Cevap):
    id: int
    isbn: str
    baslik: str
    barkod: str
    alis_tarihi: date
    son_teslim_tarihi: date
    iade_tarihi: date | None = None
    uzatildi: bool
    kayip: bool
    gecikme_gunu: int


class CezaCevap(_Cevap):
    id: int
    odunc_id: int
    neden: str
    tutar: float
    gecikme_gunu: int
    odenen: float
    kalan_borc: float
    odendi_mi: bool
    affedildi: bool


class IadeCevap(BaseModel):
    odunc: OduncCevap
    ceza: CezaCevap | None = None


class OdemeIstek(BaseModel):
    tutar: float | None = Field(default=None, gt=0)
    yontem: str = "KART"


class BorcCevap(BaseModel):
    toplam_borc: float
    cezalar: list[CezaCevap]


# ---- rezervasyon / bildirim
class RezervasyonIstek(BaseModel):
    isbn: str


class RezervasyonCevap(_Cevap):
    id: int
    isbn: str
    baslik: str
    durum: str
    tarih: datetime
    hazir_tarihi: datetime | None = None
    sira: int | None = None
    kapak_url: str | None = None


class BildirimCevap(_Cevap):
    id: int
    mesaj: str
    tarih: datetime
    okundu: bool


# ---- yönetici
class OduncYoneticiCevap(OduncCevap):
    ogrenci_adi: str
    ogrenci_no: str | None = None


class CezaYoneticiCevap(CezaCevap):
    ogrenci_adi: str
    ogrenci_no: str | None = None
    baslik: str


class GecikmeSatiri(BaseModel):
    odunc_id: int
    ogrenci_no: str | None
    ogrenci_adi: str
    baslik: str
    son_teslim_tarihi: date
    gecikme_gunu: int
    tahmini_ceza: float


class GecikmeRaporuCevap(_Cevap):
    id: int
    olusturma_tarihi: date
    toplam_ceza: float
    satirlar: list[GecikmeSatiri]


class GecikmeRaporuOzetCevap(BaseModel):
    id: int
    olusturma_tarihi: date
    toplam_ceza: float
    kayit_sayisi: int


class ArkaplanCevap(BaseModel):
    video_url: str | None = None


class UyeDetayCevap(BaseModel):
    uye: KullaniciCevap
    aktif_oduncler: list[OduncCevap]
    cezalar: list[CezaCevap]
    toplam_borc: float

