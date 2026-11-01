# 05 · Shuffle SOAR: Otomatik Müdahale

## Neden Shuffle?

Ticari bir SOAR ürününün orkestrasyon mantığını ücretsiz ve açık kaynak bir platformda deneyimlemek için seçildi. Sürükle-bırak playbook tasarımı ve geniş API entegrasyon kütüphanesi sunuyor.

## Kurulum

Ayrı bir Ubuntu Server VM'de Docker ve Docker Compose ile:

| Konteyner | Görevi |
|---|---|
| backend | API ve workflow yönetimi |
| frontend | Web arayüzü |
| Orborus | Her playbook adımını izole bir konteynerde çalıştıran yürütme motoru |
| veritabanı | Workflow ve çalıştırma kayıtları |

Orborus izolasyonu sayesinde bir adımda hatalı kod çalışsa bile ana sisteme sıçramıyor.

## Workflow

Üç case study için **tek** bir merkezi workflow kullanılıyor:

```mermaid
flowchart LR
    A[Webhook<br/>Splunk Alert] --> B[Execute Python<br/>Python Parser]
    B --> C[HTTP<br/>Telegram API]
    B -->|should_block == true| D[HTTP<br/>pfSense REST API]
```

![Shuffle workflow](images/shuffle-workflow.png)

1. **Webhook:** Splunk alarmının JSON çıktısını yakalar.
2. **Python Parser:** `search_name` alanından hangi alarmın tetiklendiğini anlar, saldırgan IP'sini ayrıştırır ve doğrular, MITRE tekniğini etiketler, engelleme kararını (`should_block`) verir. Kod: [`parser.py`](../soar/shuffle/parser.py)
3. **Telegram:** Alarm adı, kaynak, detay, payload ve MITRE etiketini içeren mesajı gönderir.
4. **pfSense:** Koşul sağlanırsa WAN'ın en üstündeki `SOC-Auto-Block` kuralını REST API ile PATCH ederek IP'yi engeller.

## API anahtarlarının saklanması

Splunk, Wazuh, Telegram bot token'ı ve pfSense API anahtarları playbook içine gömülmedi. Hepsi Shuffle'ın şifreli kimlik bilgisi deposunda tutuluyor ve hiçbir adım açık metin olarak göstermiyor. Bu repodaki kodda da anahtar yok.

## Dayanıklılık

| Mekanizma | Uygulama |
|---|---|
| Retry | AbuseIPDB sorgu adımına 3 deneme, artan bekleme süresi (exponential backoff) |
| Önbellek | Kısa süre içinde tekrar sorgulanan IP için sonucun API'ye gitmeden önbellekten dönmesi |
| Versiyonlama | Shuffle her kayıtta yeni sürüm tutuyor, hatalı değişiklikte geri dönülebiliyor |
| Fallback (tasarım ilkesi) | Dış servis tüm denemelere rağmen yanıt vermezse otomatik engelleme yerine analiste manuel inceleme bildirimi |

## İlk tasarım ve evrim

İlk playbook tasarımında IP, engellemeden önce **AbuseIPDB**'de sorgulanıyor ve skor %80'in üzerindeyse engelleniyordu. Ölçümlerde bu adım zincirin en yavaş adımı çıktı ve önbellekleme eklendi.

Lab'daki saldırgan IP'leri özel ağ aralığında olduğu için AbuseIPDB skoru anlamlı bir sonuç vermiyor. Bu yüzden case study'lerin son halinde engelleme kararı alarm türüne ve IP'nin geçerliliğine göre veriliyor. İtibar sorgusu gerçek dış IP'ler için yeniden devreye alınabilecek bir adım olarak duruyor.

## Karşılaşılan sorunlar

| Sorun | Çözüm |
|---|---|
| Webhook'a veri gelmiyor | pfSense'te Splunk → Shuffle trafiği varsayılan red kuralına takılıyordu; özel izin kuralı eklendi |
| JSON parse hatası | Nginx'in `\x22` kaçışlı POST gövdesi Shuffle'da parse hatasına yol açıyordu; sanitize fonksiyonu eklendi |
| Windows alarmlarında IP regex'e uymuyor | `IpAddress` alanı `::ffff:x.x.x.x` (IPv4-mapped IPv6) formatında geliyordu; regex'ten önce önek temizlendi |
| Engelleme kuralı etkisiz | Bkz. [01-pfsense.md](01-pfsense.md#otomatik-engelleme-kuralı) |
