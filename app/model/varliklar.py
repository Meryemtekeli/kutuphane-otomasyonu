"""Varlık (model) sınıfları. Class diagram'daki 11 sınıfın karşılığı.

Kullanici (soyut) <|-- Ogrenci, Yonetici   -> tek tabloda miras (single table inheritance)
Kitap 1 -- 0..* Nusha 1 -- 0..* OduncKaydi 1 -- 0..1 Ceza 1 -- 0..* Odeme
"""
from __future__ import annotations

import enum
from datetime import date, datetime

from sqlalchemy import Boolean, Column, Date, DateTime, Enum, Float, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .. import config, zaman
from ..veri.database import Base


class Rol(str, enum.Enum):
    OGRENCI = "OGRENCI"
    YONETICI = "YONETICI"


class UyeDurum(str, enum.Enum):
    AKTIF = "AKTIF"
    BLOKLU = "BLOKLU"
    MEZUN = "MEZUN"


class NushaDurum(str, enum.Enum):
    MEVCUT = "MEVCUT"
    ODUNCTE = "ODUNCTE"
    REZERVE = "REZERVE"      # sırası gelen kişi için ayrıldı
    KAYIP = "KAYIP"
    HASARLI = "HASARLI"


class RezDurum(str, enum.Enum):
    BEKLIYOR = "BEKLIYOR"
    HAZIR = "HAZIR"          # kitap ayrıldı, kişinin 48 saati var
    ALINDI = "ALINDI"
    IPTAL = "IPTAL"
    SURESI_DOLDU = "SURESI_DOLDU"


# ---------------------------------------------------------------- Kullanıcılar
class Kullanici(Base):
    __tablename__ = "kullanici"

    id: Mapped[int] = mapped_column(primary_key=True)
    ad_soyad: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    sifre_hash: Mapped[str] = mapped_column(String(100))
    rol: Mapped[Rol] = mapped_column(Enum(Rol))
    durum: Mapped[UyeDurum] = mapped_column(Enum(UyeDurum), default=UyeDurum.AKTIF)
    basarisiz_giris: Mapped[int] = mapped_column(default=0)
    kilit_bitis: Mapped[datetime | None] = mapped_column(DateTime)
    ogrenci_no: Mapped[str | None] = mapped_column(String(20), unique=True)
    bolum: Mapped[str | None] = mapped_column(String(100))
    sicil_no: Mapped[str | None] = mapped_column(String(20))

    __mapper_args__ = {"polymorphic_on": "rol"}


class Ogrenci(Kullanici):
    __mapper_args__ = {"polymorphic_identity": Rol.OGRENCI}


class Yonetici(Kullanici):
    __mapper_args__ = {"polymorphic_identity": Rol.YONETICI}


# ---------------------------------------------------------------- Kitap / Nüsha
class Kitap(Base):
    __tablename__ = "kitap"

    id: Mapped[int] = mapped_column(primary_key=True)
    isbn: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    baslik: Mapped[str] = mapped_column(String(200), index=True)
    yazar: Mapped[str] = mapped_column(String(150), index=True)
    kategori: Mapped[str] = mapped_column(String(80), index=True)
    yayinevi: Mapped[str | None] = mapped_column(String(120))
    fiyat: Mapped[float] = mapped_column(Float, default=100.0)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    kapak_dosya: Mapped[str | None] = mapped_column(String(255), nullable=True)

    nushalar: Mapped[list[Nusha]] = relationship(back_populates="kitap", cascade="all, delete-orphan")

    @property
    def kapak_url(self) -> str | None:
        return f"/uploads/{self.kapak_dosya}" if self.kapak_dosya else None


    @property
    def toplam_adet(self) -> int:
        return sum(1 for n in self.nushalar if n.durum != NushaDurum.KAYIP)

    @property
    def mevcut_adet(self) -> int:
        return sum(1 for n in self.nushalar if n.durum == NushaDurum.MEVCUT)

    def musait_mi(self) -> bool:
        return self.mevcut_adet > 0

    @property
    def musait(self) -> bool:
        return self.musait_mi()


class Nusha(Base):
    """Kitabın barkodlu fiziksel kopyası."""
    __tablename__ = "nusha"

    id: Mapped[int] = mapped_column(primary_key=True)
    barkod: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitap.id"))
    durum: Mapped[NushaDurum] = mapped_column(Enum(NushaDurum), default=NushaDurum.MEVCUT)

    kitap: Mapped[Kitap] = relationship(back_populates="nushalar")
    odunc_kayitlari: Mapped[list[OduncKaydi]] = relationship(back_populates="nusha")


# ---------------------------------------------------------------- Ödünç / Ceza / Ödeme
class OduncKaydi(Base):
    __tablename__ = "odunc_kaydi"

    id: Mapped[int] = mapped_column(primary_key=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"), index=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey("nusha.id"), index=True)
    alis_tarihi: Mapped[date] = mapped_column(Date)
    son_teslim_tarihi: Mapped[date] = mapped_column(Date)
    iade_tarihi: Mapped[date | None] = mapped_column(Date)
    uzatildi: Mapped[bool] = mapped_column(Boolean, default=False)
    kayip: Mapped[bool] = mapped_column(Boolean, default=False)

    ogrenci: Mapped[Kullanici] = relationship()
    nusha: Mapped[Nusha] = relationship(back_populates="odunc_kayitlari")
    ceza: Mapped[Ceza | None] = relationship(back_populates="odunc", uselist=False)

    def gecikme_gunu_hesapla(self, referans: date | None = None) -> int:
        bitis = self.iade_tarihi or referans or zaman.bugun()
        return max(0, (bitis - self.son_teslim_tarihi).days)

    def gecikmis_mi(self, referans: date | None = None) -> bool:
        return self.iade_tarihi is None and self.gecikme_gunu_hesapla(referans) > 0

    @property
    def gecikme_gunu(self) -> int:
        return self.gecikme_gunu_hesapla()

    @property
    def isbn(self) -> str:
        return self.nusha.kitap.isbn

    @property
    def baslik(self) -> str:
        return self.nusha.kitap.baslik

    @property
    def barkod(self) -> str:
        return self.nusha.barkod

    @property
    def ogrenci_adi(self) -> str:
        return self.ogrenci.ad_soyad

    @property
    def ogrenci_no(self) -> str | None:
        return self.ogrenci.ogrenci_no


class Ceza(Base):
    __tablename__ = "ceza"

    id: Mapped[int] = mapped_column(primary_key=True)
    odunc_id: Mapped[int] = mapped_column(ForeignKey("odunc_kaydi.id"), unique=True)
    tutar: Mapped[float] = mapped_column(Float)
    gecikme_gunu: Mapped[int] = mapped_column(default=0)
    neden: Mapped[str] = mapped_column(String(20), default="GECIKME")   # GECIKME | KAYIP
    olusturma_tarihi: Mapped[date] = mapped_column(Date)
    affedildi: Mapped[bool] = mapped_column(Boolean, default=False)

    odunc: Mapped[OduncKaydi] = relationship(back_populates="ceza")
    odemeler: Mapped[list[Odeme]] = relationship(back_populates="ceza")

    @staticmethod
    def tutar_hesapla(gecikme_gunu: int, kitap_fiyati: float) -> float:
        """Günlük ceza x gün; ceza kitabın bedelini geçemez."""
        return round(min(gecikme_gunu * config.GUNLUK_CEZA, kitap_fiyati), 2)

    @property
    def odenen(self) -> float:
        return round(sum(o.tutar for o in self.odemeler), 2)

    @property
    def kalan_borc(self) -> float:
        if self.affedildi:
            return 0.0
        return max(0.0, round(self.tutar - self.odenen, 2))

    @property
    def odendi_mi(self) -> bool:
        return self.kalan_borc <= 0

    @property
    def ogrenci_adi(self) -> str:
        return self.odunc.ogrenci.ad_soyad

    @property
    def ogrenci_no(self) -> str | None:
        return self.odunc.ogrenci.ogrenci_no

    @property
    def baslik(self) -> str:
        return self.odunc.baslik


class Odeme(Base):
    __tablename__ = "odeme"

    id: Mapped[int] = mapped_column(primary_key=True)
    ceza_id: Mapped[int] = mapped_column(ForeignKey("ceza.id"), index=True)
    tutar: Mapped[float] = mapped_column(Float)
    tarih: Mapped[datetime] = mapped_column(DateTime)
    yontem: Mapped[str] = mapped_column(String(20), default="KART")     # NAKIT | KART

    ceza: Mapped[Ceza] = relationship(back_populates="odemeler")


# ---------------------------------------------------------------- Rezervasyon / Bildirim
class Rezervasyon(Base):
    __tablename__ = "rezervasyon"

    id: Mapped[int] = mapped_column(primary_key=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"), index=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitap.id"), index=True)
    nusha_id: Mapped[int | None] = mapped_column(ForeignKey("nusha.id"))
    durum: Mapped[RezDurum] = mapped_column(Enum(RezDurum), default=RezDurum.BEKLIYOR)
    tarih: Mapped[datetime] = mapped_column(DateTime)
    hazir_tarihi: Mapped[datetime | None] = mapped_column(DateTime)

    ogrenci: Mapped[Kullanici] = relationship()
    kitap: Mapped[Kitap] = relationship()

    @property
    def isbn(self) -> str:
        return self.kitap.isbn

    @property
    def baslik(self) -> str:
        return self.kitap.baslik

    @property
    def kapak_url(self) -> str | None:
        return self.kitap.kapak_url if self.kitap else None


class Bildirim(Base):
    __tablename__ = "bildirim"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"), index=True)
    mesaj: Mapped[str] = mapped_column(String(300))
    tarih: Mapped[datetime] = mapped_column(DateTime)
    okundu: Mapped[bool] = mapped_column(Boolean, default=False)


# ---------------------------------------------------------------- Ayarlar
class Ayar(Base):
    __tablename__ = "ayar"

    anahtar: Mapped[str] = mapped_column(String(50), primary_key=True)
    deger: Mapped[str] = mapped_column(String(255))


# ---------------------------------------------------------------- Gecikme raporu
gecikme_raporu_kayit = Table(
    "gecikme_raporu_kayit", Base.metadata,
    Column("rapor_id", ForeignKey("gecikme_raporu.id"), primary_key=True),
    Column("odunc_id", ForeignKey("odunc_kaydi.id"), primary_key=True),
)


class GecikmeRaporu(Base):
    __tablename__ = "gecikme_raporu"

    id: Mapped[int] = mapped_column(primary_key=True)
    olusturma_tarihi: Mapped[date] = mapped_column(Date)
    toplam_ceza: Mapped[float] = mapped_column(Float, default=0.0)

    kayitlar: Mapped[list[OduncKaydi]] = relationship(secondary=gecikme_raporu_kayit)

    def toplam_ceza_hesapla(self) -> float:
        return round(sum(
            Ceza.tutar_hesapla(k.gecikme_gunu_hesapla(self.olusturma_tarihi), k.nusha.kitap.fiyat)
            for k in self.kayitlar), 2)

    @property
    def satirlar(self) -> list[dict]:
        return [{
            "odunc_id": k.id,
            "ogrenci_no": k.ogrenci.ogrenci_no,
            "ogrenci_adi": k.ogrenci.ad_soyad,
            "baslik": k.baslik,
            "son_teslim_tarihi": k.son_teslim_tarihi,
            "gecikme_gunu": k.gecikme_gunu_hesapla(self.olusturma_tarihi),
            "tahmini_ceza": Ceza.tutar_hesapla(k.gecikme_gunu_hesapla(self.olusturma_tarihi),
                                               k.nusha.kitap.fiyat),
        } for k in self.kayitlar]
