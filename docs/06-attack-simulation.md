# 06 · Saldırı Simülasyonu: 3 Case Study

Her senaryo aynı zinciri izliyor: **Kali'den saldırı → Splunk'ta SPL ile tespit → Shuffle ile pfSense'te otomatik engelleme → Telegram bildirimi.** Hedefler DMZ'deki OWASP Juice Shop (192.168.20.30:8080) ve LAN'daki Domain Controller (192.168.10.10). Saldırgan: Kali, 192.168.32.185.

Keşif aşamasında hedef Nmap ile servis versiyon tespitiyle de tarandı ve trafik Burp Suite üzerinden incelendi. Juice Shop'taki arama kutusunda yansıyan XSS de test edildi. Aşağıdaki üç senaryo ise uçtan uca otomatik müdahaleye bağlananlar.

---

## Case Study 1: Directory Scanning (T1595.003)

**Saldırı:** Saldırı zincirinin ilk adımı. Saldırgan henüz bir zafiyeti istismar etmeden saldırı yüzeyini haritalıyor.

```bash
gobuster dir -u http://192.168.20.30:8080 -w /usr/share/wordlists/dirb/common.txt \
  --exclude-length 9393 -o /tmp/gobuster_rest.txt -t 10
```

**Tespit:** [`case1_directory_scanning.spl`](../detections/splunk/case1_directory_scanning.spl)

- `count` değil `dc(uri)` kritik: tekrar eden istek değil, **çeşitlilik** aranıyor.
- Statik dosyalar (jpg, css, js) ve sürekli çalışan endpoint'ler (`socket.io`, `whoami`) filtrelendi.
- 10 saniyelik pencere, otomatik araç hızını normal kullanıcı davranışından ayırıyor.
- Yaklaşım: **davranışsal / volumetrik**.

**Sonuç:** 10 saniyelik pencerede 1034 farklı URI. Alarm tetiklendi, IP pfSense'te engellendi.

**Zorluklar:**

| Sorun | Çözüm |
|---|---|
| Kali DMZ'ye erişemiyor | WAN'a eksik pass kuralı eklendi, "Block private networks" kapatıldı |
| Juice Shop bir SPA olduğu için bilinmeyen her URL'ye 200 dönüyor | gobuster'da `--exclude-length` ile sabit boyutlu yanıtlar elendi |
| Statik asset istekleri (resim, css, js) alarmı yanlışlıkla tetikliyor | Sorgunun başında filtrelenerek false positive giderildi |

---

## Case Study 2: SQL Injection (T1190)

**Saldırı:** Login formuna `' OR 1=1 --` payload'ı gönderildi ve yönetici hesabının JWT token'ı ele geçirildi. Saldırgan yetkilendirme kontrolünü atlayarak **ilk erişimi** kazandı.

```bash
curl -s -X POST http://192.168.20.30:8080/rest/user/login \
  -H "Content-Type: application/json" \
  -d '{"email":"'"'"' OR 1=1 --","password":"x"}' | python3 -m json.tool
```

**Tespit:** [`case2_sqli_login.spl`](../detections/splunk/case2_sqli_login.spl)

- Payload POST gövdesinde gidiyor; standart `access_combined` formatı bunu göstermiyor.
- İki katmanlı çözüm: Nginx `log_format`'a `$request_body` eklendi, Splunk'ta `rex` ile ayrıştırıldı.
- Regex SQLi'ye özgü kombinasyonları arıyor (`OR 1=1`, `UNION SELECT`); tek bir apostrof yeterli değil.
- Yaklaşım: **imza tabanlı**.

**Zorluklar:**

| Sorun | Çözüm |
|---|---|
| Varsayılan Nginx formatı POST gövdesini içermiyor | Özel `log_format` ve `client_body_buffer_size` |
| Gövdedeki geçersiz JSON kaçış karakterleri (`\x22`) Shuffle'da parse hatası | Sanitize fonksiyonu |
| Otomatik oluşturulan pfSense kuralı listenin altına düşüp hiç eşleşmiyor | Sabit, en üstte duran tek kuralı PATCH ile güncelleme |

---

## Case Study 3: RDP Brute Force (T1110)

**Saldırı:** Domain Controller'daki bir hesaba RDP üzerinden tekrarlanan parola denemeleri. Başarılı bir deneme saldırganın domain'e ilk girişini sağlıyor.

```bash
hydra -l Administrator -P /usr/share/wordlists/rockyou.txt rdp://192.168.10.10
```

**Tespit:** [`case3_brute_force.spl`](../detections/splunk/case3_brute_force.spl)

- Tek başına eşik aşımı yeterli değil. İkinci sorgu, 4625'lerin ardından aynı kullanıcı için 4624 gelip gelmediğini kontrol ediyor. Bu, "sadece deneme" ile **gerçek ihlali** ayıran adım.
- `IpAddress` alanı sonradan eklendi: saldırganın kaynağı bilinmeden sınırlama (containment) kararı alınamaz.
- 5 dakikalık pencere ve 5'ten fazla deneme eşiği, meşru parola unutkanlığıyla karışmayacak şekilde ayarlandı.
- Yaklaşım: **anomali ve imza arası**: hem hacim hem sonuç (başarılı oturum) kontrol ediliyor.

**Sonuç:** 5 dakikada aynı kaynaktan 78 başarısız deneme tespit edildi. Hydra geçerli parolayı buldu; korelasyon sorgusu ardından gelen başarılı oturumu gösterdi.

**Zorluklar:**

| Sorun | Çözüm |
|---|---|
| `IpAddress` alanı `::ffff:x.x.x.x` (IPv4-mapped IPv6) formatında | Regex'ten önce önek temizlendi |
| Splunk'ta `Once` tetikleme ile alan bazlı Suppress birlikte kullanılamadı | `For each result` seçildi |
| Hydra'nın RDP modülü deneysel; bazı FreeRDP bağlantı hataları | Hatalara rağmen doğru kimlik bilgisi tespit edildi ve raporlandı |

---

## Uçtan uca doğrulama

Senaryo baştan sona tekrar çalıştırıldı: Nmap taraması → SQL Injection → Splunk alarmı → Shuffle'ın IP'yi pfSense'te engellemesi → Telegram bildirimi. Zincirin hiçbir manuel müdahale olmadan işlediği doğrulandı.

![Telegram bildirimleri](images/telegram-alerts.png)
