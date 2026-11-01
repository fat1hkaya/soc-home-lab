# 02 · Wazuh ve Sysmon: Uç Nokta Görünürlüğü

## Neden Wazuh?

Ticari bir EDR lisansına girmeden benzer görünürlük elde etmek için seçildi. Wazuh tek platformda host tabanlı saldırı tespiti (HIDS) ve dosya bütünlük izleme (FIM) sunuyor.

## Kurulum

Ubuntu Server üzerinde **tek düğümlü** mimari:

| Bileşen | Görevi |
|---|---|
| Manager | Ajanlardan gelen veriyi toplar, kurallara göre analiz eder |
| Indexer | Verileri aranabilir şekilde saklar |
| Dashboard | Web arayüzü |

Host'taki 64 GB RAM sayesinde Indexer'ın JVM heap ayarları büyütüldü.

## Ajanlar

- Windows sistemlere PowerShell ile **sessiz kurulum** (silent install)
- Manager ile iletişim TCP **1514** üzerinden şifreli

![Wazuh ajanları](images/wazuh-endpoints.png)

## File Integrity Monitoring

Windows'taki kritik dizinler için `ossec.conf` üzerinden FIM kuralları etkinleştirildi. Bir test yapılandırma dosyası değiştirilerek alarmın panele düştüğü doğrulandı.

## Wazuh → Splunk

Wazuh'un JSON formatındaki alarmları Splunk Universal Forwarder ile okutuldu, `props.conf` ile doğru ayrıştırma sağlandı. Böylece uç noktadaki bir olay ile pfSense'ten gelen dış IP logu Splunk'ta tek bir korelasyon kuralıyla izlenebiliyor.

## Sysmon

DC ve Windows 11 makinelerine Sysmon kuruldu. Temel olarak SwiftOnSecurity yapılandırması kullanıldı ve lab'a göre düzenlendi. Özellikle izlenen olaylar:

| Event ID | Olay | Neden önemli |
|---|---|---|
| 3 | Ağ bağlantısı | Beklenmeyen dış bağlantılar |
| 10 | Süreç erişimi (LSASS) | Mimikatz gibi kimlik bilgisi dökme araçları |
| 22 | DNS sorgusu | DNS tünelleme, DGA |

**Öğrenilen nokta:** Varsayılan SwiftOnSecurity yapılandırması gürültüyü azaltmak için bazı sistem süreçlerini dışlıyor. Bu dışlamalar, kasıtlı oluşturulan zafiyetli servis hesaplarının aktivitesini de filtreliyordu. Test senaryoları kaçmasın diye bazı filtreler gevşetildi.

## DNS görünürlüğü

DNS tünelleme, DGA ve fast flux gibi teknikler DNS sorgu logları olmadan tespit edilemez. Bu yüzden şu kaynaklar Splunk'a eklendi:

- pfSense DNS çözümleyicisinin sorgu logları
- Domain Controller'ın DNS sunucusu sorgu logları
- Uç noktalarda Sysmon Event ID 22

Uç nokta ve DNS sunucusu tarafındaki kayıtlar çapraz doğrulanabiliyor.

![DNS tabanlı tehdit tespiti](images/dns-threat-detection.png)
