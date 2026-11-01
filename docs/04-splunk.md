# 04 · Splunk: Merkezi SIEM

Splunk Enterprise 9.2.1, DMZ'de 192.168.20.20.

## Veri kaynakları

| index | sourcetype | Kaynak |
|---|---|---|
| `wineventlog` | `XmlWinEventLog` / `WinEventLog` | DC ve Windows 11 (Universal Forwarder) |
| `sysmon` | `XmlWinEventLog` | Sysmon Operational kanalı |
| `juiceshop` | `access_combined` | Nginx access log, POST gövdesi dahil |
| (pfSense) | syslog | UDP 514 |
| (Wazuh) | JSON | Wazuh alarm dosyası, `props.conf` ile ayrıştırma |

## Nginx'te POST gövdesini loglamak

SQL Injection payload'ı URL'de değil **POST gövdesinde** gider. Nginx'in varsayılan `combined` formatı gövdeyi içermediği için case 2 ilk denemede görünmüyordu. Çözüm iki katmanlı:

1. Nginx'te özel bir `log_format` tanımlandı ve satırın sonuna `body="$request_body"` eklendi. `client_body_buffer_size` gövdenin bellekte tutulacağı kadar büyütüldü.
2. Splunk'ta gövde `rex` ile ayrıştırıldı (bkz. [case2](../detections/splunk/case2_sqli_login.spl)).

Örnek format (lab'daki yapılandırmanın mantığı):

```nginx
log_format with_body '$remote_addr - $remote_user [$time_local] '
                     '"$request" $status $body_bytes_sent '
                     '"$http_referer" "$http_user_agent" body="$request_body"';

server {
    listen 8080;
    client_body_buffer_size 16k;
    access_log /var/log/nginx/juiceshop_access.log with_body;
    location / { proxy_pass http://127.0.0.1:3000; }
}
```

> Nginx, `$request_body` değerini JSON karakterlerini `\x22` gibi kaçış dizileriyle yazar. Shuffle tarafında bu yüzden bir temizleme fonksiyonu gerekti (bkz. [05-shuffle-soar.md](05-shuffle-soar.md)).

## Alarm yapılandırması

Her case study bir **zamanlanmış arama + alarm** olarak kaydedildi:

| Ayar | Değer |
|---|---|
| Trigger condition | Number of results > 0 |
| Trigger | **For each result** |
| Alert action | Webhook → Shuffle webhook URI |

**Öğrenilen nokta:** `Once` tetikleme seçeneğiyle alan bazlı **Suppress** birlikte kullanılamadı. `For each result` seçildi; her sonuç satırı ayrı bir webhook çağrısı olarak Shuffle'a gidiyor.

## Sorgu yazım prensipleri

- Aramaya her zaman `index` ve `sourcetype` ile başla, veri setini erken daralt.
- Hacim yerine **çeşitlilik** gereken yerde `dc()` kullan (case 1).
- Tek başına eşik aşımı yerine **sonuç** kontrolü ekle: başarısız denemelerin ardından başarı geldi mi? (case 3)
- Bilinen gürültüyü (statik dosyalar, health check endpoint'leri) sorgunun başında ele.

Daha kapsamlı komut referansı için: [Splunk-SPL-Rehberi.pdf](Splunk-SPL-Rehberi.pdf)
