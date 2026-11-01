# 01 · pfSense: Segmentasyon ve Otomatik Engelleme

## Kurulum

- pfSense CE 2.8.1, VMware üzerinde sanal makine
- WAN arayüzü ev ağının NAT çıkışına, LAN ve OPT1 ayrı sanal switch'lere bağlandı
- Suricata paketi kurulu

## Kural tasarımı

pfSense kuralları yukarıdan aşağıya işlenir ve **ilk eşleşen kazanır**. Bu yüzden:

- En spesifik izin kuralları en üste, genel red en alta yerleştirildi.
- DMZ'deki hedef uygulamaya yalnızca Kali makinesinin IP'sinden erişime izin verildi (en az ayrıcalık).
- AD sunucusunun dışarıya sınırsız çıkışı sıkılaştırılmış kurallarla engellendi (mikro-segmentasyon).

![WAN kuralları](images/pfsense-wan-rules.png)

### Otomatik engelleme kuralı

WAN kural listesinin en üstünde Shuffle'ın yönettiği tek bir kural duruyor:

| Alan | Değer |
|---|---|
| Action | Block |
| Source | Shuffle tarafından yazılan saldırgan IP'si |
| Description | `SOC-Auto-Block: <alarm adı>` |

İlk tasarımda Shuffle her alarmda **yeni** bir kural oluşturuyordu. Yeni kurallar listenin altına eklendiği için izin kurallarından sonra geliyor ve hiç eşleşmiyordu. Çözüm olarak her zaman en üstte duran tek bir kural, REST API üzerinden **PATCH** ile güncelleniyor.

![Otomatik engelleme kuralı](images/pfsense-auto-block-rule.png)

## Log iletimi

`Status → System Logs → Settings → Remote Logging` üzerinden firewall logları Splunk'a (192.168.20.20, UDP 514) gönderiliyor.

## Doğrulama

Kurulum sonunda her segmentten diğerine beklenen ve beklenmeyen bağlantılar elle test edildi:

- LAN → DMZ erişimi planlandığı gibi kısıtlı
- WAN → LAN erişimi yok

Testler sırasında bir kuraldaki yazım hatasının DMZ'ye planlanandan geniş erişim verdiği fark edildi ve düzeltildi. Bir kuralın yazılması yetmiyor, test edilerek doğrulanması gerekiyor.

## Karşılaşılan sorunlar

| Sorun | Neden | Çözüm |
|---|---|---|
| Kali DMZ'ye erişemiyor | WAN'da pass kuralı eksik; **Block private networks** açık (Kali de özel IP kullanıyor) | Pass kuralı eklendi, ayar kapatıldı |
| Splunk webhook'u Shuffle'a ulaşmıyor | Sıkı segmentasyondaki varsayılan red kuralı | İlgili port için özel izin kuralı |
| Otomatik oluşturulan engelleme kuralı çalışmıyor | Yeni kural listenin altına ekleniyor | En üstte sabit tek kural + PATCH |
