# KTÜ Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi

**IST4017 Web Programlama — Dönem Projesi (Proje 1)**

Üyelerin kitap kataloğunda metin ve kategori bazlı arama yapıp nüsha durumlarını inceleyebildiği, rafta nüshası kalmamış kitaplar için rezervasyon sırasına girip kitap iade edildiğinde **WebSocket üzerinden canlı bildirim** alabildiği ve ödünç süresini uzatabildiği; kütüphanecilerin ise katalog/nüsha yönetimi, barkodla ödünç verme, iade alma ve gecikmiş ödünç takibini yürüttüğü tam yığın (full-stack) web uygulamasıdır.

---

## Özellikler

### Zorunlu Gereksinimler
- **Rol Tabanlı Erişim ve Sahiplik Denetimi:** Ziyaretçi, Üye (`uye`) ve Kütüphaneci (`kutuphaneci`) rolleri; sunucu tarafında `401` (kimliksiz) ve `403` (yetkisiz / başkasına ait kaynak) ayrımı.
- **Kitap ve Nüsha Kataloğu:** Benzersiz ISBN kısıtlı kitaplar ve benzersiz barkodlu nüshalar (`rafta`, `oduncte`, `kayip` durumları); dinamik kategori filtresi (`?kategori=`), sıralama (`?sirala=`) ve sayfalama (`?sayfa=&boyut=`).
- **Transaction Güvenceli Ödünç ve İade:** 14 günlük ödünç süresi, üye başına en çok 3 aktif ödünç sınırı (`409`), aynı nüshaya eşzamanlı tek aktif ödünç kuralı (uygulama kontrolü + SQLite `BEGIN IMMEDIATE` kilidi + `ux_oduncler_aktif_nusha` kısmi `UNIQUE` indeksi). İade edilen kayıtlar silinmez, `iadeTarihi` ile denetim izi olarak saklanır.
- **Rezervasyon Kuyruğu:** Yalnızca rafta müsait nüshası olmayan kitaplara rezervasyon yapılabilir (`409`); aynı kitaba mükerrer aktif rezervasyon engellenir (`409`); üye yalnız kendi rezervasyonunu iptal edebilir (`403`).
- **Gecikme Takibi:** Son iade tarihi geçen aktif ödünçler hem üyenin `Hesabım` sayfasında hem kütüphaneci panelinde belirgin biçimde vurgulanır; kütüphaneci panelinde `GET /oduncler?gecikmis=true` filtresi bulunur.

### Ek Puan Genişletmeleri
- **E1 — WebSocket ile Canlı Rezervasyon Bildirimi:** Ödünçteki bir nüsha iade alındığında sıradaki en eski `bekliyor` rezervasyon otomatik `hazir` durumuna geçer ve ilgili üyenin açık sekmesine `/ws/bildirimler` üzerinden anlık bildirim düşer.
- **E3 — Güvenlik Sertleştirme:** `/auth/token` uç noktasında sabit pencereli hız sınırlayıcı (60 saniyede 5 deneme, aşımında `429` + `Retry-After`), 6 HTTP güvenlik başlığı (`CSP`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`), istek gövdesi boyut sınırı (`413`), `?q=` arama parametresi uzunluk sınırı (`max_length=100` → `422`), `X-Request-Id` destekli hassas veri sızdırmayan JSON günlükleme ve genel `500` istisna işleyicisi.
- **E4 — Metin Araması:** `?q=` sorgu parametresi ile başlık, yazar ve ISBN alanlarında büyük/küçük harf duyarsız arama; kategori filtresi ve sayfalamayla birlikte URL (`useSearchParams`) üzerinde korunur.
- **E5 — Ödünç Süresi Uzatma:** Kitap için bekleyen/hazır rezervasyon yoksa aktif ödünç bir defaya mahsus **+7 gün** uzatılabilir (`POST /oduncler/{odunc_id}/uzat`).

---

## Teknoloji Yığını ve Araç Sürümleri

| Katman | Teknoloji / Sürüm |
| :--- | :--- |
| **Arka Uç** | Python `3.11+` (`3.11` / `3.12`), FastAPI `~0.141`, Pydantic `~2.13`, pydantic-settings `~2.15`, Uvicorn `~0.52` |
| **Veritabanı** | SQLite 3, SQLAlchemy `~2.0` (`Mapped`, `select()`, kısmi `UNIQUE` indeks) |
| **Kimlik Doğrulama** | `bcrypt ~5.0`, `PyJWT ~2.13`, OAuth2 Password Bearer (`application/x-www-form-urlencoded`) |
| **Ön Yüz** | Node.js `24 LTS` (en az `22+`), npm `10+`, React `19`, TypeScript `~7.1`, Vite `8`, `react-router` `8`, Düz CSS |
| **Test ve Doğrulama** | `pytest ~8.3`, `httpx ~0.27` (`FastAPI TestClient`), `tsc --noEmit` |

---

## Kurulum

Depoyu klonladıktan sonra proje kök dizinine (`web_proje/`) geçin.

### 1. Arka Uç (`sunucu/`) Kurulumu

**Windows (PowerShell):**
```powershell
cd sunucu
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
Copy-Item .env.example .env
```

**Linux / macOS:**
```bash
cd sunucu
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

> `sunucu/.env` dosyasını açıp `SECRET_KEY` değerini güçlü, rastgele bir metinle güncelleyin (ör. `python -c "import secrets; print(secrets.token_hex(32))"`).

### 2. Ön Yüz (`istemci/`) Kurulumu

Yeni bir terminalde:
```bash
cd istemci
npm install
```

---

## Çalıştırma, Tohum Verisi ve Testler

### 1. Örnek (Tohum) Veriyi Yükleme
`sunucu/` dizininde (sanal ortam etkinken):
```bash
python -m app.tohum
```
Bu komut `kutuphane.db` dosyasını oluşturur; kütüphaneci ve üye hesaplarını, örnek kitapları, nüshaları ve 1 adet gecikmiş ödünç kaydını yükler.

### 2. Arka Uç Sunucusunu Başlatma
`sunucu/` dizininde:
```bash
uvicorn app.main:app --reload
```
- API kök adresi: http://localhost:8000
- Etkileşimli OpenAPI (Swagger) dokümantasyonu: http://localhost:8000/docs

### 3. Ön Yüz Geliştirme Sunucusunu Başlatma
`istemci/` dizininde:
```bash
npm run dev
```
- Uygulama adresi: http://localhost:5173

### 4. Testleri ve Derleme Kontrollerini Çalıştırma

**Arka uç test paketi (86 test):**
```bash
cd sunucu
pytest -v
```
*(Proje kök dizininden doğrudan `pytest` komutuyla da çalıştırılabilir. Testler izole `:memory:` SQLite veritabanı ve `tmp_path` bildirim dizini kullanır; mevcut `kutuphane.db` verinize zarar vermez.)*

**Ön yüz tip denetimi ve üretim derlemesi:**
```bash
cd istemci
npx tsc --noEmit
npm run build
```

---

## Deneme Hesapları

`python -m app.tohum` çalıştırıldıktan sonra aşağıdaki hazır hesaplarla giriş yapabilirsiniz:

| Rol | Kullanıcı Adı | Şifre | Yetki Özeti |
| :--- | :--- | :--- | :--- |
| **Ziyaretçi** | *(Giriş yapmadan)* | — | Kataloğu arar/filtreler, kitap detaylarını ve barkod bazlı nüsha durumlarını görür. |
| **Üye** (`uye`) | `uye1` | `uye12345` | Ödünçteki kitaba rezervasyon yapar/iptal eder, canlı hazır bildirimi alır, ödünçlerini görür ve +7 gün süre uzatır. |
| **Kütüphaneci** (`kutuphaneci`) | `kutuphaneci` | `kutuphaneci123` | Kitap/nüsha ekler, düzenler, siler, `kayip` işaretler; barkodla ödünç verir, iade alır, gecikmiş ödünçleri listeler. |

---

## Ek Puan Özelliklerini Deneme Rehberi

1. **Canlı Rezervasyon Bildirimi (E1):**
   - Bir tarayıcıda `uye1` ile giriş yapın; rafta nüshası olmayan **Tutunamayanlar** kitabını katalogdan veya detay sayfasından rezerve edip `Hesabım` sayfasını açık bırakın (veya ikinci bir `uye2` hesabı açıp rezerve edin).
   - Gizli pencerede `kutuphaneci` ile giriş yapıp `Kütüphaneci Paneli → Tüm Ödünçler` tablosundan ilgili kitabın ödüncünü **İade Al** düğmesiyle iade alın.
   - Üyenin açık sekmesinde sayfa yenilenmeden üstte yeşil **"Rezervasyonunuz Hazır!"** bildiriminin belirdiğini ve durumun `Hazır` olduğunu gözlemleyin.
2. **Metin Araması ve URL Senkronizasyonu (E4):**
   - Ana katalogda arama kutusuna `Sabahattin`, `Clean` veya `978013` yazıp kategori ve sıralama seçin; adres çubuğundaki `?q=...&kategori=...&sayfa=...` parametrelerini kopyalayıp sayfayı yenilediğinizde görünümün korunduğunu doğrulayın.
3. **Ödünç Süresi Uzatma (E5):**
   - Kütüphaneci olarak `KTP-1001` barkodlu nüshayı `uye1` (ID: `2`) adına ödünç verin.
   - `uye1` hesabıyla `/hesabim` sayfasına gidip **+7 Gün Uzat** düğmesine tıklayın; son iade tarihinin 7 gün ileri taşındığını ve ikinci kez uzatılamadığını (`409`) gözlemleyin.
4. **Güvenlik Sertleştirme (E3):**
   - `/giris` ekranında 5 kez ardışık hatalı şifre denemesi yapın; 6. denemede hız sınırlayıcının `429` (`Çok fazla deneme yapıldı`) döndürdüğünü gözlemleyin.

---

## Uç Nokta Özeti

### REST Uç Noktaları

| Metot | Yol | Erişim | Açıklama |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Herkes | API sağlık ve karşılama mesajı (`200`). |
| `POST` | `/auth/kayit` | Herkes | Yeni üye kaydı oluşturur (`201`, çakışmada `409`, doğrulama hatasında `422`). |
| `POST` | `/auth/token` | Herkes | OAuth2 form verisiyle JWT üretir (`200`, hatalı bilgide `401`, hız aşımında `429`). |
| `GET` | `/auth/kullanicilar` | Kütüphaneci | Tüm kullanıcıları şifre alanı olmadan listeler (`200`). |
| `GET` | `/kitaplar` | Herkes | Katalog listesi; `q` (`max_length=100`), `kategori`, `sirala`, `sayfa`, `boyut` (`le=100`). |
| `GET` | `/kitaplar/kategoriler` | Herkes | Katalogda kayıtlı tekil kategorileri döner (`200`). |
| `GET` | `/kitaplar/{kitap_id}` | Herkes | Kitap detayı ve `toplamNusha` / `raftaNusha` sayaçları (`200` / `404`). |
| `POST` | `/kitaplar` | Kütüphaneci | Yeni kitap ekler (`201`, mükerrer ISBN'de `409`). |
| `PUT` | `/kitaplar/{kitap_id}` | Kütüphaneci | Kitap bilgilerini günceller (`200` / `404` / `409`). |
| `DELETE` | `/kitaplar/{kitap_id}` | Kütüphaneci | Kitabı ve nüshalarını siler (`204`; aktif ödünç varsa `409`). |
| `GET` | `/kitaplar/{kitap_id}/nushalar` | Herkes | Kitaba ait tüm nüshaları ve durumlarını listeler (`200` / `404`). |
| `POST` | `/kitaplar/{kitap_id}/nushalar` | Kütüphaneci | Kitaba yeni barkodlu nüsha ekler (`201`, mükerrer barkodda `409`). |
| `PATCH` | `/kitaplar/{kitap_id}/nushalar/{nusha_id}` | Kütüphaneci | Nüsha barkodunu veya durumunu (`rafta` ↔ `kayip`) günceller (`200` / `409`). |
| `DELETE` | `/kitaplar/{kitap_id}/nushalar/{nusha_id}` | Kütüphaneci | Ödünçte olmayan nüshayı siler (`204`; ödünçteyse `409`). |
| `GET` | `/oduncler/benim` | Giriş Yapmış | Token sahibinin kendi ödünç geçmişini döner (`200`). |
| `GET` | `/oduncler` | Kütüphaneci | Tüm ödünçleri veya `?gecikmis=true` ile yalnız gecikmiş aktif ödünçleri döner (`200`). |
| `GET` | `/oduncler/{odunc_id}` | Sahibi / Kütüphaneci | Tekil ödünç detayı (`200`; başkasının kaydına `403`, yoksa `404`). |
| `POST` | `/oduncler` | Kütüphaneci | `nushaId` ve `kullaniciId` ile 14 günlük ödünç verir (`201` / `404` / `409`). |
| `POST` | `/oduncler/barkod` | Kütüphaneci | `barkod` ve `kullaniciId` ile doğrudan ödünç verir (`201` / `404` / `409`). |
| `POST` | `/oduncler/{odunc_id}/uzat` | Sahibi / Kütüphaneci | Rezervasyonsuz aktif ödüncü 1 kez +7 gün uzatır (`200` / `403` / `409`). |
| `POST` | `/oduncler/{odunc_id}/iade` | Kütüphaneci | Ödüncü iade alır, sıradaki rezervasyonu `hazir` yapar ve WS bildirimi yollar (`200`). |
| `GET` | `/rezervasyonlar/benim` | Giriş Yapmış | Kullanıcının kendi rezervasyonlarını listeler (`200`). |
| `GET` | `/rezervasyonlar` | Kütüphaneci | Tüm rezervasyon kayıtlarını listeler (`200`). |
| `POST` | `/rezervasyonlar` | Giriş Yapmış | Rafta nüshası olmayan kitap için rezervasyon açar (`201` / `404` / `409`). |
| `DELETE` | `/rezervasyonlar/{rez_id}` | Sahibi | Kullanıcının kendi rezervasyonunu iptal eder (`204`; başkasınınki `403`). |

### WebSocket Uç Noktaları

| Kanal | Kimlik Doğrulama | Yayınlanan Olay |
| :--- | :--- | :--- |
| `WS /ws/kitaplar/{kitap_id}` | İlk mesajda `{"tip": "kimlik", "token": "<JWT>"}` (hatada `4401`) | `{"tip": "nusha_guncellendi", "nushaId": ..., "durum": "rafta"\|"oduncte"\|"kayip"}` |
| `WS /ws/bildirimler` | İlk mesajda `{"tip": "kimlik", "token": "<JWT>"}` (hatada `4401`) | `{"tip": "rezervasyon_hazir", "rezervasyonId": ..., "kitapId": ..., "kitapBaslik": ...}` |

---

## Bilinen Eksikler ve Sınırlamalar

- **Docker Compose Dağıtımı:** Konteyner yapılandırma dosyaları (`Dockerfile`, `nginx.conf`, `docker-compose.yml`) taslak olarak hazırlanmış olup üretim ortam değişkenleri (`.env.production` ve kök `.env`) ince ayarı henüz tamamlanmamıştır; yerel geliştirme kurulumu eksiksiz çalışmaktadır.
- **E-posta Bildirim Simülasyonu:** Harici SMTP sağlayıcısı kullanılmadığından ödünç verme sonrası çalışan `BackgroundTasks` görevi, e-posta gönderimini `bildirimler/odunc-{id}.txt` dosyası oluşturarak simüle eder.
- **Tek Süreçli Bellek İçi Durum:** Hız sınırlayıcı sayacı (`hiz_siniri_deposu`) ve aktif WebSocket bağlantı kümeleri uygulama belleğinde tutulduğundan çoklu süreç (multi-worker) çalıştırıldığında süreçler arası paylaşılmaz.
- **Şema Göçü (Migration):** SQLAlchemy `Base.metadata.create_all` mevcut tablolara yeni sütun eklemediğinden, ORM şeması değiştirildiğinde mevcut `kutuphane.db` silinip `python -m app.tohum` yeniden çalıştırılmalıdır.
