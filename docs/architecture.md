# Mimari

## Tasarım hedefleri

1. Yönetim/güvenlik araçları ile saldırıya açık hedefleri ağ seviyesinde ayırmak
2. Her katmandan (ağ, uç nokta, uygulama, proxy) log toplayıp tek bir SIEM'de birleştirmek
3. Tespit edilen tehdide insan müdahalesi olmadan yanıt vermek
4. Saldırganı gerçekçi şekilde "dışarıdan" (pfSense WAN tarafından) konumlandırmak

## Donanım ve sanallaştırma

- Host: 64 GB RAM, 2 TB SSD
- Hypervisor: **VMware Workstation**. Seçilme nedeni: sanal switch'ler üzerinde ince kontrol ve birden fazla izole ağ tanımlayabilme.

## Ağ segmentleri

| Segment | pfSense arayüzü | Ağ | Barındırdığı sistemler |
|---|---|---|---|
| WAN | `em0` (wan) | DHCP, ev ağı NAT çıkışı | Kali Linux saldırı makinesi (192.168.32.185) |
| LAN | `em1` (lan) | 192.168.10.0/24 | AD Domain Controller (.10), Windows 11 (.20) |
| DMZ | `em2` (opt1) | 192.168.20.0/24 | Wazuh Manager (.10), Splunk (.20), Shuffle + Nginx + Juice Shop (.30) |

![pfSense arayüzleri](images/pfsense-interfaces-cli.png)

> **Not:** Bu ortamda DMZ segmentine klasik anlamda WAN'dan doğrudan port yönlendirmesi yapılmadı; test kolaylığı için erişime pfSense kuralları üzerinden izin verildi. Güvenlik araçlarının ve hedef sunucunun bulunduğu bu segment, mimarideki rolü nedeniyle DMZ olarak adlandırıldı.

## Log akışları

| Kaynak | Taşıma yöntemi | Hedef | İçerik |
|---|---|---|---|
| AD DC, Windows 11 | Splunk Universal Forwarder | Splunk | Windows Event Log (Security, System, Application), Sysmon |
| AD DC, Windows 11 | Wazuh Agent (TCP 1514, şifreli) | Wazuh Manager | Sysmon, Event Log, FIM |
| Wazuh Manager | UF ile JSON alarm dosyası | Splunk | Wazuh güvenlik alarmları |
| pfSense | Remote Syslog, UDP 514 | Splunk | Filtre (pass/block) logları, kural tetiklenmeleri |
| Nginx | Dosya izleme | Splunk | access log (POST gövdesi dahil), error log |
| Juice Shop | Dosya izleme | Splunk | Uygulama logları |

Aynı Windows makinelerinden hem Wazuh hem Splunk UF ile **çift kanal** veri toplanıyor. Böylece Wazuh kural motorunun ürettiği alarmlar ile Splunk'taki ham olaylar karşılaştırılabiliyor.

Nginx reverse proxy iki fayda sağlıyor:

1. Uygulama konteynerinin iç adresini ve teknolojisini dış dünyadan gizliyor.
2. Tüm istekler tek noktadan geçtiği için access/error logları tutarlı formatta toplanıyor. SQL Injection denemesi hem uygulama hem proxy logunda, yani iki ayrı katmanda görünür oluyor.

## Müdahale akışı

```mermaid
sequenceDiagram
    participant K as Kali
    participant J as Nginx / Juice Shop
    participant S as Splunk
    participant SH as Shuffle
    participant P as pfSense
    participant T as Telegram
    K->>J: Tarama / SQLi / brute force
    J->>S: access_combined log (+ request_body)
    S->>S: Zamanlanmış SPL alarmı tetiklenir
    S->>SH: Webhook (JSON: search_name, result)
    SH->>SH: Python: IP ayrıştır, MITRE etiketle, should_block
    SH->>P: REST API: SOC-Auto-Block kuralını PATCH et
    SH->>T: Bot API: alarm özeti
    P--xK: Trafik engellendi
```

## Tasarım kararı: birleşik SOAR pipeline

Wazuh'un kendi yerleşik bildirim modülü doğrudan bir kanala mesaj gönderebiliyor ve bu yol Shuffle'dan geçmediği için daha düşük gecikmeli. Buna rağmen tüm alarmlar Shuffle üzerinden geçirildi:

- Doğrudan entegrasyonda alarm zenginleştirilmiyor, otomatik engelleme yapılmıyor ve merkezi kayıt tutulmuyor.
- Ölçülen gecikme farkı saniyenin küçük bir kesri mertebesinde kaldı.
- Merkezi görünürlük, bu küçük gecikmeden daha değerli bulundu.
