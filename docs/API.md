# API uçları

| Kim | Uç | Açıklama |
|---|---|---|
| Herkes | `POST /auth/kayit` | Öğrenci kaydı (şifre kuralı doğrulaması) |
| Herkes | `POST /auth/giris` | Giriş (5 hatalı denemede 15 dk kilitlenme, kalan dk bildirimi) |
| Oturumlu | `GET /auth/ben` | Aktif kullanıcı bilgileri |
| Oturumlu | `POST /auth/sifre-degistir` | Şifre güncelleme |
| Oturumlu | `GET /kitaplar` | Kitap listesi ve arama (`anahtar`, `kriter`, `sadece_musait`) |
| Oturumlu | `GET /kitaplar/{isbn}` | Kitap detayı, nüsha durumları ve rezervasyon sırası |
| Oturumlu | `GET /bildirimler` | Kullanıcı bildirimleri |
| Oturumlu | `POST /bildirimler/tumunu-oku` | Tüm bildirimleri okundu yapma |
| Öğrenci | `POST /odunc` | Kitap ödünç alma |
| Öğrenci | `GET /odunc/aktif` | Öğrencinin aktif ödünçleri |
| Öğrenci | `GET /odunc/gecmis` | Öğrencinin geçmiş ödünçleri |
| Öğrenci | `POST /odunc/{id}/iade` | Ödünç iade etme |
| Öğrenci | `POST /odunc/{id}/uzat` | Süre uzatma (+7 gün) |
| Öğrenci | `GET /borc` | Ceza ve ödeme dökümü |
| Öğrenci | `POST /ceza/{id}/ode` | Ceza borcu ödeme (kısmi veya tam) |
| Öğrenci | `POST/GET/DELETE /rezervasyon` | Rezervasyon işlemleri |
| Yönetici | `POST/PUT/DELETE /yonetici/kitaplar` | Kitap ekleme, güncelleme, silme |
| Yönetici | `POST /yonetici/kitaplar/{isbn}/kapak` | Kitap kapak fotoğrafı yükleme (JPEG/PNG/WEBP, ≤2MB, magic bytes) |
| Yönetici | `DELETE /yonetici/kitaplar/{isbn}/kapak` | Kitap kapağını diskten ve kayıttan silme |
| Yönetici | `POST /yonetici/kitaplar/{isbn}/nusha` | Kitaba yeni nüshalar ekleme |
| Yönetici | `GET /yonetici/uyeler` | Üye listesi ve arama |
| Yönetici | `GET /yonetici/uyeler/{id}` | Üye detay özeti (ödünçler, borçlar) |
| Yönetici | `POST /yonetici/uyeler/{id}/blokla\|aktif-et\|mezun-et` | Üye durum yönetimi |
| Yönetici | `GET /yonetici/oduncler` | Tüm aktif ödünçler |
| Yönetici | `POST /yonetici/odunc/{id}/kayip` | Kayıp kitap işleme (bedel + 20 TL) |
| Yönetici | `GET /yonetici/cezalar` | Ceza listesi |
| Yönetici | `POST /yonetici/ceza/{id}/af` | Ceza affetme |
| Yönetici | `GET /yonetici/gecikme-raporu` | Gecikme raporu |
| Yönetici | `GET /yonetici/gecikme-raporu/csv` | Gecikme raporu CSV dışa aktarımı |
| Yönetici | `POST /yonetici/bildirimleri-uret` | Hatırlatma ve gecikme bildirimlerini üretme |
| Yönetici | `GET /yonetici/istatistik` | Yönetim paneli gerçek istatistikleri |
| Yönetici | `GET /yonetici/hareketler` | Canlı işlem akışı |
| Sistem | `GET /saglik` | Sistem sağlık durumu |

Etkileşimli doküman için uygulama çalışırken `/docs` adresini açın.
