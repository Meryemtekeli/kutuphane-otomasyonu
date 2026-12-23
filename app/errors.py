class KutuphaneHatasi(Exception):
    durum_kodu = 400


class IsKuraliHatasi(KutuphaneHatasi):
    """İş kuralı ihlali (stok yok, limit aşıldı, borç var...)."""
    durum_kodu = 400


class KimlikHatasi(KutuphaneHatasi):
    durum_kodu = 401


class YetkiHatasi(KutuphaneHatasi):
    durum_kodu = 403


class BulunamadiHatasi(KutuphaneHatasi):
    durum_kodu = 404
