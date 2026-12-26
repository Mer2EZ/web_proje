# KTÜ Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi — Proje Raporu

- **Ders:** IST4017 Web Programlama (2026–2027 Güz)
- **Proje:** Proje 1 — Kampüs Kütüphanesi Ödünç ve Rezervasyon Sistemi
- **Hazırlayan(lar):** `[Ad Soyad — Öğrenci No]` *(Teslim öncesi kendi bilgilerinizle güncelleyiniz)*
- **Tarih:** Aralık 2026

---

## 1. Giriş ve Kullanıcı Rolleri

Bu proje, üniversite kütüphanesindeki kitap ve fiziksel nüsha envanterinin yönetilmesi, ödünç verme/iade süreçlerinin veritabanı bütünlüğü korunarak yürütülmesi, gecikmiş ödünçlerin izlenmesi ve rafta nüshası bulunmayan kitaplar için sıraya dayalı rezervasyon ile gerçek zamanlı bildirim sağlanması amacıyla geliştirilmiştir. Ön yüzde **React 19 + TypeScript (Vite, React Router)**, arka uçta **FastAPI + Pydantic v2 + SQLAlchemy 2.0 + SQLite** ve kimlik doğrulamada **OAuth2 Password Bearer + bcrypt + PyJWT** yığını kullanılmıştır.

Sistem üç ayrı kullanıcı rolü etrafında tasarlanmıştır:

1. **Ziyaretçi (Giriş Yapmamış Kullanıcı):** Hesap açmadan kataloğu görüntüler; başlık, yazar ve ISBN alanlarında metin araması (`?q=`), dinamik kategori filtrelemesi (`?kategori=`), sıralama (`?sirala=`) ve sayfalama yapar. Kitap detay sayfasında (`/kitaplar/:id`) kitabın künye bilgilerini ve her fiziksel nüshanın barkod ile anlık durumunu (`Rafta`, `Ödünçte`, `Kayıp`) inceler.
2. **Üye (`rol='uye'`):** Ziyaretçi yetkilerine ek olarak, rafta müsait nüshası kalmamış kitaplar için rezervasyon sırasına girer (`POST /rezervasyonlar`), bekleyen veya hazır rezervasyonunu iptal eder (`DELETE /rezervasyonlar/{id}`), kitap iade edildiğinde açık sekmesinde canlı WebSocket bildirimi alır. `Hesabım` (`/hesabim`) sayfasında kendi ödünç ve rezervasyon geçmişini görür, gecikmiş ödünç uyarılarını takip eder ve rezervasyonu olmayan aktif ödüncünü bir kez 7 gün uzatır (`POST /oduncler/{id}/uzat`).
3. **Kütüphaneci (`rol='kutuphaneci'`):** Katalogda kitap ekler, düzenler ve aktif ödüncü yoksa siler; kitaplara barkodlu nüsha ekler, nüsha barkodunu veya durumunu (`rafta` ↔ `kayip`) günceller ve ödünçte olmayan nüshaları siler. Barkod veya nüsha ID üzerinden üyeye 14 günlüğüne ödünç verir, iade alır, tüm rezervasyonları/kullanıcıları görüntüler ve gecikmiş ödünçleri (`GET /oduncler?gecikmis=true`) filtreleyerek takip eder.

---

## 2. Mimari Şema ve Klasör Yapısı

Uygulama, istemci ile sunucunun kesin bir JSON/WebSocket sözleşmesiyle ayrıldığı katmanlı bir mimariye sahiptir. İstekler sunucuya girdiğinde dıştan içe doğru dört güvenlik ve gözlemlenebilirlik middleware katmanından geçer, ardından FastAPI bağımlılık enjeksiyonu (`Depends`) ile kimlik/rol denetimi yapılır ve iş kuralları `KutuphaneServisi` depo katmanında tek bir SQLite transaction'ı (`BEGIN IMMEDIATE`) içinde yürütülür.

```mermaid
flowchart LR
    subgraph Istemci["Ön Yüz (React 19 + TypeScript + Vite)"]
        UI["5 Sayfa (Router)\nKatalog, Detay, Giriş/Kayıt,\nHesabım, Kütüphaneci"]
        CTX["AuthContext + Hook'lar\nuseAuth, useYukle,\nuseKitapSocket, useBildirimSocket"]
        UI --> CTX
    end

    subgraph Sunucu["Arka Uç (FastAPI + Python 3.12)"]
        MW["Middleware Yığını (Dıştan İçe)\n1. IstekGunluk (X-Request-Id)\n2. GovdeSiniri (413)\n3. GuvenlikBasliklari (CSP/HSTS)\n4. CORSMiddleware"]
        ROT["Rotalar + Depends Yetki\nauth, kitaplar, oduncler,\nrezervasyonlar, ws"]
        SRV["KutuphaneServisi (depo.py)\nİş Kuralları & Transaction"]
        BG["BackgroundTasks\n(bildirim.py) & BaglantiYoneticisi"]
        MW --> ROT --> SRV
        ROT --> BG
    end

    DB[("SQLite (kutuphane.db)\nSQLAlchemy 2.0 ORM\nBEGIN IMMEDIATE")]

    CTX <-->|"REST JSON + JWT\nWebSocket (/ws/*)"| MW
    SRV <--> DB
```

### Klasör Yapısı

```text
web_proje/
├── README.md                  # Kurulum, çalıştırma, deneme hesapları ve API özeti
├── RAPOR.pdf                  # Proje raporu
├── pytest.ini                 # Kök dizin pytest yapılandırması
├── docker-compose.yml         # Çoklu servis dağıtım tanımı (sunucu + nginx)
├── sunucu/                    # FastAPI arka uç uygulaması
│   ├── .env.example           # Örnek ortam değişkenleri şablonu
│   ├── requirements.txt       # Üretim bağımlılıkları
│   ├── requirements-dev.txt   # Geliştirme/test bağımlılıkları (pytest, httpx)
│   ├── app/
│   │   ├── main.py            # Uygulama girişi, middleware sırası ve router kaydı
│   │   ├── ayarlar.py         # pydantic-settings ile tip güvenli .env okuma
│   │   ├── veritabani.py      # Engine, SessionLocal ve BEGIN IMMEDIATE yazma kilidi
│   │   ├── orm_modeller.py    # SQLAlchemy 2.0 tabloları ve kısmi UNIQUE indeks
│   │   ├── modeller.py        # Pydantic v2 girdi/çıktı şemaları (camelCase)
│   │   ├── depo.py            # KutuphaneServisi veri erişim ve iş kuralları katmanı
│   │   ├── guvenlik.py        # bcrypt şifre özetleme ve PyJWT üretim/doğrulama
│   │   ├── bagimliliklar.py   # mevcut_kullanici (401) ve kutuphaneci_gerekli (403)
│   │   ├── hiz_siniri.py      # /auth/token sabit pencereli hız sınırlayıcı (429)
│   │   ├── guvenlik_basliklari.py, govde_siniri.py, gunluk.py, hata_isleyici.py
│   │   ├── bildirim.py        # BackgroundTasks bildirim simülasyonu
│   │   ├── tohum.py           # Tek komutla örnek veri yükleyici
│   │   ├── rotalar/           # auth.py, kitaplar.py, oduncler.py, rezervasyonlar.py
│   │   └── ws/                # yonetici.py, mesajlar.py, rotalar.py (/ws/*)
│   └── tests/                 # 13 modülde 86 otomatik pytest testi
└── istemci/                   # React 19 + TypeScript ön yüz uygulaması
    ├── src/
    │   ├── App.tsx, App.css   # Router, üst menü ve canlı bildirim çubuğu
    │   ├── types.ts           # API sözleşmesiyle birebir eşleşen TS arayüzleri
    │   ├── auth/AuthContext.tsx
    │   ├── api/               # istemci.ts, auth.ts, kitaplar.ts, islemler.ts
    │   ├── hooks/             # useYukle.ts, useKitapSocket.ts, useBildirimSocket.ts
    │   └── pages/             # Katalog, KitapDetay, Giris, Hesabim, KutuphaneciPaneli
    └── package.json, tsconfig.json, vite.config.ts
```

---

## 3. Varlık–İlişki (ER) Şeması

Veritabanında `kullanicilar` dışında 4 ana iş tablosu (`kitaplar`, `nushalar`, `oduncler`, `rezervasyonlar`) ve 5 adet `1–N` ilişki yer alır. Bir kitap silindiğinde (aktif ödüncü yoksa) `cascade="all, delete-orphan"` ile bağlı nüshaları, geçmiş iade kayıtları ve rezervasyonları kademeli temizlenir.

```mermaid
erDiagram
    KULLANICILAR ||--o{ ODUNCLER : "odunc_alir (1:N)"
    KULLANICILAR ||--o{ REZERVASYONLAR : "rezerve_eder (1:N)"
    KITAPLAR ||--o{ NUSHALAR : "fiziksel_kopya (1:N, cascade)"
    KITAPLAR ||--o{ REZERVASYONLAR : "sira_kaydi (1:N, cascade)"
    NUSHALAR ||--o{ ODUNCLER : "gecmis_ve_aktif (1:N, cascade)"

    KULLANICILAR {
        int id PK
        string kullanici_adi UK
        string eposta
        string sifre_ozeti
        string rol "uye | kutuphaneci"
        string olusturma_zamani
    }
    KITAPLAR {
        int id PK
        string baslik
        string yazar
        string isbn UK
        int yayin_yili
        string kategori
        string raf_kodu
    }
    NUSHALAR {
        int id PK
        int kitap_id FK
        string barkod UK
        string durum "rafta | oduncte | kayip"
    }
    ODUNCLER {
        int id PK
        int nusha_id FK "Kismi UK: durum='aktif'"
        int kullanici_id FK
        string alis_tarihi
        string son_iade_tarihi
        string iade_tarihi "nullable"
        string durum "aktif | iade"
        bool uzatildi
    }
    REZERVASYONLAR {
        int id PK
        int kitap_id FK
        int kullanici_id FK
        string olusturma_zamani
        string durum "bekliyor | hazir | iptal | tamamlandi"
    }
```

---

## 4. Uç Nokta Tablosu ve Yetki Matrisi

Aşağıdaki matris, tüm REST ve WebSocket uç noktalarının üç kullanıcı rolüne göre beklenen HTTP/WS yanıt davranışını göstermektedir:

| Metot ve Yol | Ziyaretçi (Tokensiz) | Üye (`rol='uye'`) | Kütüphaneci (`rol='kutuphaneci'`) |
| :--- | :---: | :---: | :---: |
| `GET /`, `GET /kitaplar`, `GET /kitaplar/kategoriler` | `200` | `200` | `200` |
| `GET /kitaplar/{id}`, `GET /kitaplar/{id}/nushalar` | `200` / `404` | `200` / `404` | `200` / `404` |
| `POST /auth/kayit` | `201` / `409` / `422` | `201` / `409` | `201` / `409` |
| `POST /auth/token` (Hız sınırlı: 5/60sn) | `200` / `401` / `429` | `200` / `401` / `429` | `200` / `401` / `429` |
| `GET /auth/kullanicilar` | `401` | `403` | `200` |
| `POST /kitaplar`, `PUT /kitaplar/{id}` | `401` | `403` | `201` veya `200` / `409` |
| `DELETE /kitaplar/{id}` | `401` | `403` | `204` (aktif ödünçte `409`) |
| `POST /kitaplar/{id}/nushalar` | `401` | `403` | `201` / `404` / `409` |
| `PATCH` ve `DELETE /kitaplar/{id}/nushalar/{nid}` | `401` | `403` | `200` veya `204` (ödünçte `409`) |
| `GET /oduncler/benim` | `401` | `200` (yalnız kendi) | `200` (yalnız kendi) |
| `GET /oduncler` (`?gecikmis=true`) | `401` | `403` | `200` (tüm/gecikmiş kayıtlar) |
| `GET /oduncler/{id}` | `401` | Sahibi `200`, başkası `403` | `200` / `404` |
| `POST /oduncler`, `POST /oduncler/barkod` | `401` | `403` | `201` / `404` / `409` |
| `POST /oduncler/{id}/uzat` (+7 gün, 1 kez) | `401` | Sahibi `200`/`409`, başkası `403` | `200` / `409` |
| `POST /oduncler/{id}/iade` | `401` | `403` | `200` / `404` / `409` |
| `GET /rezervasyonlar/benim` | `401` | `200` (yalnız kendi) | `200` (yalnız kendi) |
| `GET /rezervasyonlar` | `401` | `403` | `200` |
| `POST /rezervasyonlar` | `401` | `201` (rafta varsa/sırada `409`) | `201` / `409` |
| `DELETE /rezervasyonlar/{id}` | `401` | Sahibi `204`, başkası `403` | Sahibi `204`, başkası `403` |
| `WS /ws/kitaplar/{id}`, `WS /ws/bildirimler` | Kapanış `4401` | İlk mesajda JWT ile `Açık` | İlk mesajda JWT ile `Açık` |

---

## 5. Tasarım Kararları, Gerekçeleri ve Tehdit Modeli

### Karar 1: Kısmi `UNIQUE` İndeks ve `BEGIN IMMEDIATE` ile Eşzamanlı Ödünç Koruması
- **Problem:** İade edilen ödünç kayıtları denetim izi için silinmeyip `durum='iade'` olarak saklandığından aynı `nusha_id` tabloda zaman içinde defalarca yer alır; standart bir `UNIQUE(nusha_id)` kısıtı bir nüshanın ikinci kez ödünç verilmesini imkânsız kılar. Öte yandan yalnızca Python kodunda `if nusha.durum != "rafta"` kontrolü yapmak, aynı anda gelen iki istekte yarış durumuna (TOCTOU race condition) açıktır.
- **Karar ve Gerekçe:** SQLite üzerinde `sqlite_where=(OduncDB.durum == "aktif")` koşuluyla `ux_oduncler_aktif_nusha` kısmi `UNIQUE` indeksi tanımlanmış ve her SQLAlchemy bağlantısında `BEGIN IMMEDIATE` etkinleştirilmiştir. Böylece yazma niyeti olan ikinci transaction birincisi bitene kadar bekletilir, herhangi bir yarış durumunda veritabanı `IntegrityError` fırlatır ve servis katmanı `rollback()` yapıp istemciye temiz bir `409 Conflict` döner.

### Karar 2: WebSocket Kimlik Doğrulamasında URL Yerine Uygulama Katmanı İlk Mesajı
- **Problem:** Tarayıcı `WebSocket` API'si özel `Authorization: Bearer` HTTP başlığı göndermeye izin vermez. Token'ı `?token=<JWT>` sorgu parametresiyle taşımak ise gizli anahtarın sunucu erişim günlüklerine, tarayıcı geçmişine ve vekil sunucu kayıtlarına düz metin sızmasına yol açar.
- **Karar ve Gerekçe:** Bağlantı `accept()` edildikten hemen sonra sunucu istemciden `{"tip": "kimlik", "token": "..."}` şemasında ilk mesajı bekler; doğrulama başarısızsa soket `BaglantiYoneticisi` kümesine hiç eklenmeden `4401` uygulama koduyla kapatılır. Ayrıca kitap bazlı kanal (`/ws/kitaplar/{id}`) ile kullanıcı bazlı bildirim kanalı (`/ws/bildirimler`) ayrılarak bir üyenin `rezervasyon_hazir` bildiriminin başka kullanıcılara sızması önlenmiştir.

### Karar 3: ORM ve Pydantic (`to_camel`) Modellerinin Ayrılması ve Zincirleme `Depends`
- **Problem:** SQLAlchemy ORM nesnelerinin doğrudan dışarı döndürülmesi `sifre_ozeti` gibi hassas sütunların yanlışlıkla sızması (mass exposure) riskini doğurur ve Python'un `snake_case` geleneği ile TypeScript/JSON dünyasının `camelCase` geleneği arasında uyumsuzluk yaratır.
- **Karar ve Gerekçe:** Veritabanı tabloları (`orm_modeller.py`) ile API sözleşmesi (`modeller.py`) tamamen ayrılmış; `TemelSema` üzerinde `alias_generator=to_camel` kullanılarak arka uçta `son_iade_tarihi`, ön yüzde `sonIadeTarihi` standartları korunmuştur. Yetkilendirmede `kutuphaneci_gerekli` bağımlılığı `mevcut_kullanici` üzerine zincirlenerek kod tekrarı olmadan tüm rotalarda tutarlı `401` / `403` ayrımı sağlanmıştır.

### Karar 4: Dıştan İçe Güvenlik Middleware Sıralaması ve Kısa Tehdit Modeli (E3)
- **Gerekçe:** Starlette'te son eklenen middleware en dışta çalışır. `IstekGunlukMiddleware` en dışa konularak `413`, `429` veya `401` ile erken reddedilen isteklerin bile `X-Request-Id` alması ve şifre/kullanıcı adı sızdırmadan denetim izine yazılması sağlanmıştır.

| Tehdit (STRIDE / OWASP) | Hedef Yüzey | Uygulanan Karşı Önlem |
| :--- | :--- | :--- |
| **Kaba Kuvvet (Brute Force)** | `POST /auth/token` | IP başına 60 sn'de 5 deneme sınırı (`429` + `Retry-After`) ve `bcrypt` maliyet faktörü. |
| **Bozuk Erişim / IDOR (A01)** | `/oduncler/{id}`, `/rezervasyonlar/{id}` | İstemciden `kullaniciId` alınmaz, JWT `sub` iddiasından okunur; sahiplik ihlali `403` döner. |
| **SQL Enjeksiyonu (A03)** | `?kategori=`, `?q=`, `?sirala=` | SQLAlchemy parametreli `where()` ifadeleri ve `SIRALAMA_ALANLARI` sütun beyaz listesi (`Literal`). |
| **XSS ve Tıklama Hilesi** | Metin alanları ve tarayıcı | React JSX otomatik kaçışlaması + `Content-Security-Policy` (`frame-ancestors 'none'`) ve `X-Frame-Options: DENY`. |
| **Kaynak Tüketimi / DoS** | Büyük JSON ve liste sorguları | `GovdeSiniriMiddleware` (1 MB üstü `413`), `?boyut=` (`le=100`) ve `?q=` (`max_length=100` → `422`). |
| **Hata ve Gizli Bilgi Sızıntısı** | Beklenmeyen istisnalar / loglar | `genel_500_isleyici` ham traceback gizler; günlükleyici şifre ve kullanıcı adını loglamaz. |

---

## 6. Numaralı Ekran Görüntüleri

1. **Şekil 1 — Ana Katalog Sayfası (`/`):** Ziyaretçi ve üyelerin başlık/yazar/ISBN araması (`?q=`), dinamik kategori seçimi, sıralama ve sayfalama yaptığı katalog görünümü.
2. **Şekil 2 — Kitap Detay ve Nüsha Durumları (`/kitaplar/:id`):** Kitap künyesi ile barkod aramalı, 5'erli sayfalanmış nüsha durum tablosu (`Rafta`, `Ödünçte`, `Kayıp`) ve `Rezerve Et` aksiyonu.
3. **Şekil 3 — Giriş ve Kayıt Sayfaları (`/giris`, `/kayit`):** OAuth2 form tabanlı giriş ve Pydantic şifre sınırı (8–72 karakter) doğrulamalı kayıt arayüzü.
4. **Şekil 4 — Üye Hesabım Sayfası (`/hesabim`):** Gecikmiş ödünçlerin kırmızı satır/rozet ile vurgulandığı, `+7 Gün Uzat` düğmesinin ve `Hazır` rezervasyon durumunun yer aldığı üye ekranı.
5. **Şekil 5 — Canlı WebSocket Rezervasyon Bildirimi:** Ödünçteki kitap iade alındığı anda sıradaki üyenin açık sekmesinde beliren *"Rezervasyonunuz Hazır!"* canlı bildirim çubuğu.
6. **Şekil 6 — Kütüphaneci Paneli (`/kutuphaneci`):** Barkod ile ödünç verme, kitap/nüsha ekleme-düzenleme-silme, `kayip` işaretleme ve 5'erli sayfalanmış/aramalı *Gecikmiş Ödünçler* yönetim ekranı.

---

## 7. Test Özeti

Arka uç test paketi, her test için `StaticPool` ile paylaşılan izole `:memory:` SQLite veritabanı ve `tmp_path` bildirim dizini kuran **13 test modülü ve toplam 86 otomatik `pytest` testinden** oluşur (gerçek dosya kilidi yarışı için `test_esz_zamanli.py` ayrı dosya tabanlı SQLite + `ThreadPoolExecutor` kullanır). Ön yüzde `npx tsc --noEmit` ve `npm run build` sıfır hata ile doğrulanmıştır.

| Test Modülü | Test Sayısı | Kapsanan Senaryolar |
| :--- | :---: | :--- |
| `test_auth.py` | 10 | Kök rota, kayıt (`201`/`409`), şifre sınırları (`422`), giriş (`200`/`401`), kullanıcı listesi şifre gizliliği, süresi dolmuş JWT (`401`). |
| `test_yetki.py` | 16 | Herkese açık okuma rotaları, 12 kütüphaneci rotası için parametrik `401` vs `403` matrisi, sahiplik kontrolleri. |
| `test_kitaplar.py` | 13 | Kitap/nüsha CRUD, dinamik kategoriler, `?q=` araması, `?sirala=`, sayfalama, ISBN/barkod tekilliği (`409`), `kayip` nüsha ve cascade silme. |
| `test_oduncler.py` | 11 | Ödünç ve iade, kısmi indeks (iade sonrası tekrar ödünç), 3 kitap sınırı (`409`), barkodla ödünç, `?gecikmis=true`, +7 gün süre uzatma kuralları. |
| `test_rezervasyonlar.py` | 9 | Rezervasyon açma, rafta nüsha varken `409`, mükerrerlik `409`, iptal, yeniden rezervasyon ve iade sonrası sıradaki kaydın `hazir` olması. |
| `test_ws.py` | 7 | Ödünç/iade/barkod nüsha yayınları, `/ws/bildirimler` canlı `rezervasyon_hazir` bildirimi, geçersiz token/şema (`4401`) ve kanal izolasyonu. |
| `test_saldiri.py` | 6 | IDOR (`403`), XSS düz saklama, SQL enjeksiyonu sızdırmazlığı, `?boyut=` ve `?q=` uzunluk aşımı (`422`), sıralama beyaz listesi (`422`). |
| `test_basliklar.py`, `test_cors.py`, `test_gunluk.py`, `test_bildirim.py`, `test_hiz_siniri.py`, `test_esz_zamanli.py` | 14 | 6 güvenlik başlığı, `413` gövde sınırı, `500` hata gizleme, CORS, `X-Request-Id` ve hassas veri sızdırmayan log, arka plan bildirimi, `429` hız sınırı, eşzamanlı `ThreadPoolExecutor` yarışı (`[201, 409]`). |
| **Toplam** | **86** | **`86 passed` (`pytest -v`) + `tsc --noEmit` & `vite build` hatasız** |

---

## 8. Kaynaklar ve Yapay Zekâ (YZ) Kullanımı

### Kaynaklar
1. IST4017 Web Programlama Ders Notları ve Hafta 6–14 Kod Örnekleri (Doç. Dr. Tolga Berber, KTÜ).
2. FastAPI Resmi Dokümantasyonu — Security, OAuth2 with Password & JWT, WebSockets, Background Tasks (https://fastapi.tiangolo.com).
3. SQLAlchemy 2.0 Dokümantasyonu — Declarative Mapping, `select()`, SQLite Partial Indexes (https://docs.sqlalchemy.org/en/20/).
4. Pydantic v2 & pydantic-settings Dokümantasyonu — Alias Generators, Field Validators (https://docs.pydantic.dev/latest/).
5. React 19 & React Router Dokümantasyonu — Hooks, Context, `useSearchParams` (https://react.dev).
6. OWASP Top 10 ve HTTP Security Headers Rehberi (https://owasp.org).

### Yapay Zekâ Kullanım Beyanı

| Araç | Ne için? | Etkilenen dosyalar | Nasıl doğrulandı? |
| :--- | :--- | :--- | :--- |
| **Google Gemini (Antigravity)** | `kayip` nüsha durumu, nüsha güncelleme/silme, `?gecikmis=true` filtresi, dinamik kategori rotası ve +7 gün ödünç süre uzatma iş kurallarının uyarlanması | `sunucu/app/modeller.py`, `orm_modeller.py`, `depo.py`, `rotalar/kitaplar.py`, `rotalar/oduncler.py` | `pytest -v` (`test_kitaplar.py`, `test_oduncler.py`), Swagger UI (`/docs`) üzerinden elle deneme |
| **Google Gemini (Antigravity)** | İade sonrası sıradaki rezervasyonun `hazir` durumuna geçirilmesi ve `/ws/bildirimler` kullanıcı bazlı canlı WebSocket bildirim kanalının kurulması | `sunucu/app/ws/yonetici.py`, `ws/rotalar.py`, `istemci/src/hooks/useBildirimSocket.ts`, `App.tsx` | `test_ws.py`, `test_rezervasyonlar.py` ve iki ayrı tarayıcı oturumunda canlı iade testi |
| **Google Gemini (Antigravity)** | Ön yüzün 5 sayfalık React Router yapısına ayrılması (`KitapDetaySayfasi`, `HesabimSayfasi`, `KutuphaneciPaneli`), 5'erli tablo sayfalama ve barkod/metin filtrelerinin yazılması | `istemci/src/pages/*.tsx`, `istemci/src/api/*.ts`, `istemci/src/types.ts`, `App.css` | `npx tsc --noEmit`, `npm run lint` (`oxlint`), `npm run build` ve tarayıcıda uçtan uca akış kontrolü |
| **Google Gemini (Antigravity)** | Arka uç `pytest` test paketinin yetki matrisi, kısmi indeks, güvenlik/saldırı, eşzamanlılık ve `tmp_path` izolasyonu ile 86 teste genişletilmesi; `README.md` ve rapor taslağının düzenlenmesi | `sunucu/tests/*.py`, `pytest.ini`, `README.md`, `rapor/RAPOR.md` | `pytest -v` (86/86 başarılı test çıktısı) ve satır bazlı kod incelemesi |
