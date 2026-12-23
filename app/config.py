"""Sistem sabitleri. Hepsi ortam değişkeniyle değiştirilebilir."""
import os
import secrets
from pathlib import Path

# --- İş kuralları ---
MAX_KITAP = 3                 # aynı anda en fazla ödünç alınabilecek kitap
ODUNC_SURESI_GUN = 15         # ödünç süresi
UZATMA_GUN = 7                # süre uzatma (bir kez)
GUNLUK_CEZA = 5.0             # gecikme cezası (TL/gün, takvim günü)
KAYIP_ISLEM_UCRETI = 20.0     # kayıp kitapta kitap bedeline eklenen ücret
REZERVASYON_SAATI = 48        # sıra gelen kişinin kitabı alma süresi
HATIRLATMA_GUN = 2            # teslim tarihine kaç gün kala hatırlatma


def _gizli_anahtar(dosya: Path = Path(__file__).resolve().parent.parent / ".secret_key") -> str:
    """SECRET_KEY verilmediyse bu kuruluma özgü rastgele bir anahtar üretir.

    Kodda sabit anahtar bulunmaz: repoyu gören herkes onunla yönetici oturumu üretebilirdi.
    Anahtar git'e girmeyen bir dosyada saklanır, böylece yeniden başlatmada oturumlar düşmez.
    """
    if anahtar := os.getenv("SECRET_KEY"):
        return anahtar
    try:
        fd = os.open(dosya, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        kayitli = dosya.read_text(encoding="utf-8").strip()
        if not kayitli:
            raise RuntimeError(f"{dosya} boş. Dosyayı silip uygulamayı yeniden başlatın.") from None
        return kayitli
    yeni = secrets.token_urlsafe(48)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(yeni)
    return yeni


# --- Güvenlik ---
MAX_BASARISIZ_GIRIS = 5
KILIT_DAKIKA = 15
SECRET_KEY = _gizli_anahtar()
TOKEN_DAKIKA = 120
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))

# --- Altyapı ---
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./kutuphane.db")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@kutuphane.com")
ADMIN_SIFRE = os.getenv("ADMIN_SIFRE")  # verilmezse ilk kurulumda rastgele üretilir
DEMO_SIFRE = os.getenv("DEMO_SIFRE")    # demo öğrencileri için, verilmezse rastgele üretilir
