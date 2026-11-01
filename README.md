<div align="center">

# 🛡️ SOC Home Lab

### Logdan tespite, tespitten otomatik müdahaleye: uçtan uca bir Güvenlik Operasyon Merkezi laboratuvarı

![pfSense](https://img.shields.io/badge/pfSense-2.8.1-212121?logo=pfsense&logoColor=white)
![Splunk](https://img.shields.io/badge/Splunk-9.2.1-000000?logo=splunk&logoColor=white)
![Wazuh](https://img.shields.io/badge/Wazuh-4.8.2-3A5BA0)
![Shuffle](https://img.shields.io/badge/Shuffle-SOAR-F86B20)
![Windows Server](https://img.shields.io/badge/Windows_Server-2022-0078D6?logo=windows&logoColor=white)
![Kali](https://img.shields.io/badge/Kali-Linux-557C94?logo=kalilinux&logoColor=white)
![MITRE ATT&CK](https://img.shields.io/badge/MITRE-ATT%26CK-C8102E)
![License](https://img.shields.io/badge/license-MIT-green)

**[🌐 Portfolyo](https://fat1hkaya.github.io) · [📊 Sunum (PDF)](docs/Sunum-SOC-Case-Studies.pdf) · [📘 SPL Rehberi (PDF)](docs/Splunk-SPL-Rehberi.pdf) · [🔧 Sorunlar ve çözümler](docs/07-lessons-learned.md)**

</div>

---

> **EN · TL;DR** — A fully isolated home SOC built on VMware Workstation. pfSense segments the network into LAN / DMZ / WAN; a deliberately vulnerable Active Directory and a Windows 11 client ship Sysmon and Windows Event Logs through both Wazuh and Splunk Universal Forwarder; Nginx logs every request (including POST bodies) in front of OWASP Juice Shop. Three attacks from Kali — directory scanning (T1595.003), SQL injection login bypass (T1190) and RDP brute force (T1110) — are caught by custom SPL searches. Each alert fires a webhook into a single Shuffle SOAR workflow that parses the event, tags the MITRE technique, **blocks the attacker IP on pfSense via REST API** and **sends a Telegram alert**, with zero manual steps.

---

## 📑 İçindekiler

1. [Proje hakkında](#-proje-hakkında)
2. [Öne çıkanlar](#-öne-çıkanlar)
3. [Mimari](#-mimari)
4. [Bileşenler ve IP planı](#-bileşenler-ve-ip-planı)
5. [Log akışları](#-log-akışları)
6. [Kurulum özeti (katman katman)](#-kurulum-özeti-katman-katman)
7. [Tespit mühendisliği: 3 case study](#-tespit-mühendisliği-3-case-study)
8. [SOAR: otomatik müdahale zinciri](#-soar-otomatik-müdahale-zinciri)
9. [MITRE ATT&CK kapsamı](#-mitre-attck-kapsamı)
10. [Karşılaşılan sorunlar ve çözümler](#-karşılaşılan-sorunlar-ve-çözümler)
11. [Mimari kararlar](#-mimari-kararlar)
12. [Repo yapısı](#-repo-yapısı)
13. [Ek çalışmalar](#-ek-çalışmalar)
14. [Bu projede kullanılan yetkinlikler](#-bu-projede-kullanılan-yetkinlikler)
15. [Yol haritası](#-yol-haritası)
16. [Uyarı](#%EF%B8%8F-uyarı)
17. [Yazar](#-yazar)

---

## 🎯 Proje hakkında

2026 yazında bir bankanın Güvenlik Operasyon Merkezi'nde 36 iş günü staj yaptım. Bu süreçte bir SOC'un log kaynaklarını, korelasyon kurallarını, MITRE ATT&CK eşleştirmesini ve olay müdahalesi süreçlerini analistlerin yanında öğrendim. Ancak kurumsal ortamda yönetici yetkim olmadığı için bu mimariyi kendi ellerimle kuramıyordum.

Bu yüzden stajın son haftasında, gözlemlediğim mimarinin küçük ölçekli ama **gerçekten çalışan** bir kopyasını kendi bilgisayarımda sıfırdan kurdum. Hedefim şu soruya kanıtla cevap vermekti:

> *"Bir saldırgan ağa dokunduğu anda, hiçbir insan müdahalesi olmadan, saldırının tespit edilip saldırganın engellenmesi ve analistin haberdar edilmesi mümkün mü?"*

Cevap: Evet. Üç farklı saldırı türünde zincir uçtan uca, **sıfır manuel adımla** çalıştı.

**Bu repo neyi kanıtlıyor:**

- Farklı katmanlardan (ağ, uç nokta, kimlik, web proxy, uygulama) log toplayıp tek bir SIEM'de birleştirebilmek
- Saldırıya özgü, false positive'i düşük, açıklanabilir SPL tespitleri yazabilmek
- Tespiti otomatik müdahaleye bağlayan bir SOAR iş akışı tasarlayabilmek
- Gerçek yapılandırma sorunlarını (segmentasyon, log formatı, kural sırası, veri tipi) kök nedenine inip çözebilmek

---

## ✨ Öne çıkanlar

| | |
|---|---|
| 🧱 **7 VM, 3 segment** | pfSense ile LAN / DMZ / WAN ayrımı, en az ayrıcalık prensibiyle yazılmış kurallar |
| 🪟 **Kasıtlı zafiyetli AD** | Kerberoasting, AS-REP Roasting ve hatalı AD CS şablonu bilinçli olarak üretildi |
| 👁️ **Çift kanallı telemetri** | Her Windows makineden hem Wazuh Agent hem Splunk Universal Forwarder ile veri |
| 🔎 **3 özel SPL tespiti** | Davranışsal, imza tabanlı ve eşik + korelasyon yaklaşımları |
| ⚡ **Tam otomatik müdahale** | Splunk → Shuffle → pfSense REST API ile IP engelleme → Telegram |
| 🏷️ **MITRE etiketleme** | Her alarm T1595.003 / T1190 / T1110 ile otomatik etiketleniyor |
| 🧩 **12 gerçek sorun, 12 çözüm** | [Ayrıntılar](docs/07-lessons-learned.md) |

---

## 🏗️ Mimari

![Lab mimarisi](docs/images/architecture.png)

```mermaid
flowchart LR
    subgraph WAN
        Kali[🐉 Kali Linux<br/>192.168.32.185]
    end
    PF[🔥 pfSense<br/>WAN · LAN · OPT1]
    subgraph LAN [LAN · 192.168.10.0/24]
        DC[🪟 AD DC<br/>192.168.10.10]
        W11[💻 Windows 11<br/>192.168.10.20]
    end
    subgraph DMZ [DMZ · 192.168.20.0/24]
        WM[🦉 Wazuh Manager<br/>192.168.20.10]
        SP[📊 Splunk SIEM<br/>192.168.20.20]
        subgraph S30 [192.168.20.30]
            NG[Nginx] --> JS[🧃 Juice Shop]
            SH[⚙️ Shuffle SOAR]
        end
    end
    TG[📱 Telegram]

    Kali -- saldırı --> PF
    PF --> DC & W11
    PF --> NG
    DC & W11 -. Wazuh Agent .-> WM
    DC & W11 -. Universal Forwarder .-> SP
    WM -. security alerts .-> SP
    NG -. access + POST body .-> SP
    JS -. app logs .-> SP
    PF -. syslog UDP/514 .-> SP
    SP == webhook ==> SH
    SH == REST API: block IP ==> PF
    SH == Bot API ==> TG
```

### Ağ segmentasyonu

![pfSense arayüzleri](docs/images/pfsense-interfaces-cli.png)

| Segment | pfSense arayüzü | Ağ | Rol |
|---|---|---|---|
| **WAN** | `em0` | DHCP (ev ağı NAT çıkışı) | Saldırganın "dışarıdan" geldiği taraf |
| **LAN** | `em1` | `192.168.10.0/24` | Kimlik altyapısı ve kullanıcı istemcisi |
| **DMZ** | `em2` (OPT1) | `192.168.20.0/24` | Güvenlik araçları ve hedef web uygulaması |

> **Not:** DMZ segmentine klasik anlamda WAN'dan doğrudan port yönlendirmesi yapılmadı; test kolaylığı için erişime pfSense kurallarıyla izin verildi. Güvenlik araçlarının ve hedef sunucunun bulunduğu bu segment, mimarideki rolü nedeniyle DMZ olarak adlandırıldı.

---

## 🧰 Bileşenler ve IP planı

| Katman | Bileşen | Sürüm / Ayrıntı | IP |
|---|---|---|---|
| Host | Kişisel bilgisayar | 64 GB RAM, 2 TB SSD | – |
| Sanallaştırma | VMware Workstation | Birden fazla izole sanal switch | – |
| Firewall / Router | pfSense CE | 2.8.1, Suricata paketi | WAN DHCP · `192.168.10.1` · `192.168.20.1` |
| Kimlik | Windows Server 2022 | AD DS, DNS, AD CS · domain `soc.local` | `192.168.10.10` |
| İstemci | Windows 11 Enterprise | Domain üyesi, düşük yetkili kullanıcı | `192.168.10.20` |
| Uç nokta telemetrisi | Sysmon | SwiftOnSecurity tabanlı, lab'a göre düzenlenmiş yapılandırma | DC + W11 |
| HIDS / EDR benzeri | Wazuh (Manager + Indexer + Dashboard) | Tek düğüm, Ubuntu Server, agent v4.8.2 | `192.168.20.10` |
| SIEM | Splunk Enterprise | 9.2.1 | `192.168.20.20` |
| SOAR | Shuffle | Docker Compose: backend, frontend, Orborus, DB | `192.168.20.30` |
| Reverse proxy | Nginx | Özel `log_format` (POST gövdesi dahil) | `192.168.20.30` |
| Hedef uygulama | OWASP Juice Shop | Docker konteyneri, `:8080` | `192.168.20.30` |
| Saldırgan | Kali Linux | gobuster, curl, Hydra, Nmap, Burp Suite | `192.168.32.185` |
| Bildirim | Telegram Bot API | `Soc_Alert_Bot` | – |

---

## 🔀 Log akışları

| Kaynak | Taşıma | Hedef | İçerik |
|---|---|---|---|
| AD DC, Windows 11 | Splunk Universal Forwarder | Splunk | Security / System / Application Event Log, Sysmon Operational |
| AD DC, Windows 11 | Wazuh Agent (TCP 1514, şifreli) | Wazuh Manager | Sysmon, Event Log, File Integrity Monitoring |
| Wazuh Manager | UF ile JSON alarm dosyası (`props.conf` ile ayrıştırma) | Splunk | Wazuh kural alarmları |
| pfSense | Remote Syslog (UDP 514) | Splunk | Filtre (pass/block) logları, kural tetiklenmeleri, DNS çözümleyici sorguları |
| Nginx | Dosya izleme | Splunk | `access` (POST gövdesi dahil) ve `error` logları |
| Juice Shop | Dosya izleme | Splunk | Uygulama logları |
| Domain Controller DNS | Dosya izleme | Splunk | DNS sunucusu sorgu logları |

**Neden çift kanal?** Aynı uç noktadan hem Wazuh hem Splunk UF ile veri toplanıyor. Böylece Wazuh'un kural motorunun ürettiği alarm ile Splunk'taki ham olay yan yana karşılaştırılabiliyor; bir kaynak sorun yaşarsa diğeri görünürlüğü sürdürüyor.

**Neden Nginx?** Reverse proxy, uygulamanın iç adresini gizliyor ve tüm istekleri tek noktadan, tutarlı formatta logluyor. Bir SQL Injection denemesi hem proxy hem uygulama logunda, yani iki ayrı katmanda iz bırakıyor (savunma derinliğinin log tarafındaki karşılığı).

---

## 🛠️ Kurulum özeti (katman katman)

<details>
<summary><b>1 · pfSense: segmentasyon ve log iletimi</b></summary>

- pfSense VMware'de sanal makine olarak kuruldu; WAN ev ağının NAT çıkışına, LAN ve OPT1 ayrı sanal switch'lere bağlandı.
- Kurallar **yukarıdan aşağıya, ilk eşleşen kazanır** mantığıyla yazıldı: en spesifik izinler üstte, genel red en altta.
- DMZ'deki hedefe yalnızca Kali'nin IP'sinden erişime izin verildi; AD sunucusunun dışarıya sınırsız çıkışı engellendi.
- `Status → System Logs → Settings → Remote Logging` ile loglar Splunk'a (UDP 514) yönlendirildi.
- Her segmentten diğerine beklenen ve beklenmeyen bağlantılar elle test edildi. Bu sırada bir kuraldaki yazım hatasının DMZ'ye planlanandan geniş erişim verdiği fark edilip düzeltildi.

![WAN kuralları](docs/images/pfsense-wan-rules.png)

Ayrıntılar: [docs/01-pfsense.md](docs/01-pfsense.md)
</details>

<details>
<summary><b>2 · Active Directory: kasıtlı zafiyetli domain</b></summary>

- Windows Server 2022 üzerinde AD DS + DNS + AD CS, domain `soc.local`.
- Windows 11 istemci, pfSense üzerinden DNS yönlendirmesiyle domain'e alındı ve düşük yetkili bir kullanıcı atandı.

| Kasıtlı zafiyet | Yapılandırma | Hedeflenen saldırı |
|---|---|---|
| Kerberoasting | SPN'li (`MSSQLSvc/winsrv.soc.local:1443`), zayıf parolalı `svc_sql` hesabı | TGS biletinin çevrimdışı kırılması |
| AS-REP Roasting | Kerberos ön kimlik doğrulaması kapalı hesap | AS-REP yanıtının çevrimdışı kırılması |
| AD CS | Düşük yetkili kullanıcıya fazla talep hakkı veren sertifika şablonu | Şablon kötüye kullanımıyla yetki yükseltme (belgelendi, henüz sömürülmedi) |
| Parola politikası | Fine-Grained Password Policy bilinçli olarak uygulanmadı | Servis hesabının yalnızca varsayılan politikayla korunması |

- **GPO ile denetim ilkeleri:** Varsayılan Windows denetim ilkesi kritik olayların çoğunu kaydetmiyor. Advanced Audit Policy ile başarılı/başarısız oturum (4624/4625), süreç oluşturma (4688) ve PowerShell Script Block Logging (4104) tüm domain'de zorunlu kılındı.

![svc_sql SPN](docs/images/ad-kerberoast-spn.png)

Ayrıntılar: [docs/03-active-directory.md](docs/03-active-directory.md)
</details>

<details>
<summary><b>3 · Sysmon ve Wazuh: uç nokta görünürlüğü</b></summary>

- **Wazuh** tek düğümlü mimaride (Manager, Indexer, Dashboard) Ubuntu Server'a kuruldu; Indexer'ın JVM heap ayarları host'un 64 GB RAM'ine göre büyütüldü.
- Ajanlar PowerShell ile **sessiz kurulum** yapıldı, Manager'a TCP 1514 üzerinden şifreli bağlanıyor.
- `ossec.conf` ile kritik Windows dizinleri için **File Integrity Monitoring** açıldı; test dosyası değiştirilerek alarmın panele düştüğü doğrulandı.
- **Sysmon**, SwiftOnSecurity yapılandırması temel alınarak kuruldu. Özellikle izlenen olaylar:

| Sysmon Event ID | Olay | Neden |
|---|---|---|
| 3 | Ağ bağlantısı | Beklenmeyen dış bağlantılar |
| 10 | Süreç erişimi (`lsass.exe`) | Mimikatz gibi kimlik bilgisi dökme araçları |
| 22 | DNS sorgusu | DNS tünelleme, DGA, C2 |

> **Öğrenilen nokta:** Varsayılan SwiftOnSecurity yapılandırması gürültüyü azaltmak için bazı sistem süreçlerini dışlıyor. Bu dışlamalar kasıtlı oluşturulan zafiyetli hesapların aktivitesini de filtreliyordu; test senaryoları kaçmasın diye ilgili filtreler gevşetildi.

![Wazuh ajanları](docs/images/wazuh-endpoints.png)

Ayrıntılar: [docs/02-wazuh-sysmon.md](docs/02-wazuh-sysmon.md)
</details>

<details>
<summary><b>4 · Splunk: merkezi SIEM</b></summary>

| index | sourcetype | Kaynak |
|---|---|---|
| `wineventlog` | `XmlWinEventLog` / `WinEventLog` | DC ve Windows 11 |
| `sysmon` | `XmlWinEventLog` | Sysmon Operational |
| `juiceshop` | `access_combined` | Nginx access log (POST gövdesi dahil) |
| pfSense | syslog | UDP 514 |
| Wazuh | JSON | Wazuh alarm dosyası |

**POST gövdesini loglamak:** SQL Injection payload'ı URL'de değil POST gövdesinde gider; Nginx'in varsayılan `combined` formatı bunu içermez. Çözüm iki katmanlı oldu: Nginx'e `body="$request_body"` alanı içeren özel bir `log_format` eklendi ve `client_body_buffer_size` büyütüldü; Splunk'ta gövde `rex` ile ayrıştırıldı. Örnek yapılandırma: [docs/04-splunk.md](docs/04-splunk.md)

**Alarm yapılandırması:** Her case study bir zamanlanmış arama + alarm olarak kaydedildi. Trigger: *Number of results > 0*, tetikleme: **For each result**, aksiyon: **Webhook → Shuffle**.
</details>

<details>
<summary><b>5 · Shuffle SOAR: orkestrasyon</b></summary>

- Ayrı bir Ubuntu Server'da Docker Compose ile backend, frontend, Orborus ve veritabanı konteynerleri kuruldu. Orborus her playbook adımını izole bir konteynerde çalıştırıyor; hatalı bir adım ana sisteme sıçramıyor.
- Splunk, Wazuh, Telegram ve pfSense kimlik bilgileri playbook içine gömülmedi; Shuffle'ın **şifreli kimlik bilgisi deposunda** tutuluyor.
- Splunk → Shuffle webhook'u ilk denemede çalışmadı: pfSense'teki sıkı segmentasyon trafiği varsayılan red kuralına takıyordu. İlgili port için özel izin kuralı eklendi.

Ayrıntılar: [docs/05-shuffle-soar.md](docs/05-shuffle-soar.md)
</details>

---

## 🔎 Tespit mühendisliği: 3 case study

Her senaryo aynı zinciri izliyor: **saldırı → log → SPL alarmı → Shuffle → pfSense engellemesi → Telegram bildirimi.** Saldırgan: Kali `192.168.32.185`.

Tüm sorgular: [`detections/splunk/`](detections/splunk) · Adım adım anlatım: [docs/06-attack-simulation.md](docs/06-attack-simulation.md) · Sunum: [docs/Sunum-SOC-Case-Studies.pdf](docs/Sunum-SOC-Case-Studies.pdf)

### Case 1 · Directory Scanning (Recon) · `T1595.003`

Saldırı zincirinin ilk adımı. Saldırgan henüz bir zafiyeti istismar etmeden saldırı yüzeyini haritalıyor.

```bash
gobuster dir -u http://192.168.20.30:8080 -w /usr/share/wordlists/dirb/common.txt \
  --exclude-length 9393 -o /tmp/gobuster_rest.txt -t 10
```

```spl
index=juiceshop sourcetype=access_combined
| where NOT match(uri, "\.(jpg|jpeg|png|svg|css|js|ico|woff|woff2|gif|map)$")
| where NOT match(uri, "^/socket\.io")
| where NOT match(uri, "^/rest/user/whoami")
| bin _time span=10s
| stats count dc(uri) as unique_uris by clientip, _time
| where count > 10 AND unique_uris > 8
```

| | |
|---|---|
| **Yaklaşım** | Davranışsal / volumetrik |
| **Mantık** | Normal kullanıcı aynı sayfaları tekrar ister; tarama aracı kısa sürede çok sayıda **farklı** endpoint dener. Kritik metrik `count` değil `dc(uri)`. |
| **Gürültü azaltma** | Statik dosyalar ve sürekli çalışan endpoint'ler (`socket.io`, `whoami`) filtrelendi |
| **Sonuç** | 10 saniyelik pencerede **1034** farklı URI → alarm → IP engellendi |
| **Zorluk** | Juice Shop bir SPA olduğu için bilinmeyen her URL'ye 200 dönüyor → gobuster'da `--exclude-length`. İlk versiyonda statik asset istekleri alarmı yanlışlıkla tetikliyordu → filtrelendi. |

### Case 2 · SQL Injection ile login atlatma · `T1190`

Login formuna `' OR 1=1 --` payload'ı gönderildi ve yönetici hesabının JWT token'ı ele geçirildi. Saldırgan yetkilendirme kontrolünü atlayarak ilk erişimi kazandı.

```bash
curl -s -X POST http://192.168.20.30:8080/rest/user/login \
  -H "Content-Type: application/json" \
  -d '{"email":"'"'"' OR 1=1 --","password":"x"}' | python3 -m json.tool
```

```spl
index=juiceshop sourcetype=access_combined uri="/rest/user/login"
| rex field=_raw "body=\"(?<request_body>[^\"]*)\""
| regex request_body="(?i)('|--|\bOR\b\s+\d+\s*=\s*\d+|\bUNION\b.*\bSELECT\b)"
| table _time, clientip, request_body, status
```

| | |
|---|---|
| **Yaklaşım** | İmza tabanlı |
| **Mantık** | Regex SQLi'ye özgü kombinasyonları arıyor (`OR 1=1`, `UNION SELECT`); tek bir apostrof yeterli sayılmıyor |
| **Ön koşul** | Nginx `log_format`'ına `$request_body` eklenmesi |
| **Zorluk** | Varsayılan Nginx formatı POST gövdesini içermiyor. Gövdedeki `\x22` kaçışları Shuffle'da JSON parse hatası verdi → sanitize fonksiyonu. Otomatik oluşturulan pfSense kuralı listenin altına düşüp hiç eşleşmiyordu → en üstte sabit tek kuralı **PATCH** etme mimarisine geçildi. |

### Case 3 · RDP Brute Force · `T1110`

Domain Controller'daki bir hesaba RDP üzerinden tekrarlanan parola denemeleri. Başarılı bir deneme, saldırganın domain'e ilk girişini sağlıyor.

```bash
hydra -l Administrator -P /usr/share/wordlists/rockyou.txt rdp://192.168.10.10
```

~~~spl
``` Sorgu 1 · Eşik ```
index=wineventlog EventCode=4625
| bin _time span=5m
| stats count by TargetUserName, IpAddress, _time
| where count > 5

``` Sorgu 2 · Korelasyon: başarısız denemelerin ardından başarılı oturum geldi mi? ```
index=wineventlog (EventCode=4625 OR EventCode=4624)
| where TargetUserName="Administrator"
| table _time, EventCode, TargetUserName, IpAddress
~~~

| | |
|---|---|
| **Yaklaşım** | Anomali + imza: hem hacim hem sonuç kontrol ediliyor |
| **Mantık** | Eşik aşımı tek başına yetmez. 4625'lerin ardından gelen **4624**, "sadece deneme" ile **gerçek ihlali** ayırıyor |
| **Ayar** | 5 dakikalık pencere, 5'ten fazla deneme: meşru parola unutkanlığıyla karışmayacak eşik. `IpAddress` alanı sonradan eklendi; kaynak bilinmeden containment kararı alınamaz |
| **Sonuç** | 5 dakikada aynı kaynaktan **78** başarısız deneme, ardından başarılı oturum → engelleme |
| **Zorluk** | Windows `IpAddress`'i `::ffff:x.x.x.x` (IPv4-mapped IPv6) olarak yazıyordu → regex öncesi temizlendi. Splunk'ta `Once` ile alan bazlı Suppress birlikte çalışmadı → `For each result`. Hydra'nın RDP modülü deneysel olduğu için bazı FreeRDP hataları alındı; doğru kimlik bilgisi yine de tespit edildi. |

### Tespit yaklaşımlarının karşılaştırması

| Case | Yaklaşım | Güçlü yanı | Zayıf yanı |
|---|---|---|---|
| Directory Scanning | Davranışsal (`dc()` + zaman penceresi) | Yeni araçlara ve wordlist'lere dayanıklı | Eşik ortama göre ayarlanmalı |
| SQL Injection | İmza (regex) | Düşük false positive, açıklanabilir | Kodlanmış / gizlenmiş payload'ları kaçırabilir |
| Brute Force | Eşik + sonuç korelasyonu | Denemeyi gerçek ihlalden ayırıyor | Yavaş ve dağıtık (low-and-slow) saldırılar eşiğin altında kalabilir |

---

## ⚡ SOAR: otomatik müdahale zinciri

Üç senaryo için **tek bir merkezi** Shuffle workflow'u kullanılıyor:

```mermaid
flowchart LR
    A[🔔 Webhook<br/>Splunk Alert] --> B[🐍 Execute Python<br/>Python Parser]
    B --> C[📱 HTTP<br/>Telegram API]
    B -->|should_block == true| D[🔥 HTTP<br/>pfSense REST API]
```

![Shuffle workflow](docs/images/shuffle-workflow.png)

| Adım | Ne yapıyor |
|---|---|
| **1. Webhook** | Splunk alarmının JSON çıktısını (`search_name`, `result`) yakalar |
| **2. Python Parser** | `search_name`'den alarm türünü anlar, saldırgan IP'sini ayrıştırır ve doğrular, MITRE tekniğini etiketler, `should_block` kararını verir |
| **3. Telegram** | Alarm adı, kaynak, detay, payload ve MITRE etiketini içeren mesajı gönderir |
| **4. pfSense** | Koşul sağlanırsa WAN'ın en üstündeki `SOC-Auto-Block` kuralını REST API ile PATCH eder |

Ayrıştırıcının özü ([tam kod](soar/shuffle/parser.py)):

```python
attacker_ip = (result.get("clientip") or result.get("IpAddress") or "").replace("::ffff:", "")
is_valid_ip = bool(re.match(r"^[0-9]{1,3}(\.[0-9]{1,3}){3}$", attacker_ip))

if "Scanning" in alert_name:
    mitre = "T1595.003 - Active Scanning"
elif "SQL Injection" in alert_name:
    mitre = "T1190 - Exploit Public-Facing Application"
elif "Brute Force" in alert_name:
    mitre = "T1110 - Brute Force"
```

**Sonuç:** Telegram'a düşen bildirimler ve pfSense'te otomatik oluşan engelleme kuralı:

<p align="center">
  <img src="docs/images/telegram-alerts.png" width="48%" alt="Telegram bildirimleri">
  <img src="docs/images/pfsense-auto-block-rule.png" width="48%" alt="pfSense otomatik engelleme kuralı">
</p>

### Dayanıklılık

| Mekanizma | Uygulama |
|---|---|
| Retry | AbuseIPDB sorgu adımına 3 deneme, artan bekleme süresi (exponential backoff) |
| Önbellek | Kısa sürede tekrar sorgulanan IP için sonuç API'ye gitmeden önbellekten dönüyor |
| Versiyonlama | Shuffle her kayıtta yeni sürüm tutuyor; hatalı değişiklikte geri dönülebiliyor |
| Fallback (tasarım ilkesi) | Dış servis tüm denemelere rağmen yanıt vermezse otomatik engelleme yerine analiste manuel inceleme bildirimi |

> **İlk tasarım ve evrim:** İlk playbook'ta IP engellenmeden önce AbuseIPDB'de sorgulanıyor ve skor %80'in üzerindeyse engelleniyordu. Ölçümlerde bu adım zincirin en yavaş adımı çıktı ve önbellek eklendi. Lab'daki saldırgan IP'leri özel ağ aralığında olduğu için AbuseIPDB skoru anlamlı sonuç vermiyor; bu yüzden son halde engelleme kararı alarm türüne ve IP'nin geçerliliğine göre veriliyor. İtibar sorgusu gerçek dış IP'ler için yeniden devreye alınabilir.

---

## 🗺️ MITRE ATT&CK kapsamı

| Taktik | Teknik | Lab'daki durum |
|---|---|---|
| Reconnaissance | **T1595.003** Wordlist Scanning | ✅ Tespit + otomatik engelleme |
| Initial Access | **T1190** Exploit Public-Facing Application | ✅ Tespit + otomatik engelleme |
| Credential Access | **T1110** Brute Force | ✅ Tespit + otomatik engelleme |
| Credential Access | T1558.003 Kerberoasting | 🧪 Zafiyet hazırlandı (SPN'li zayıf hesap) |
| Credential Access | T1558.004 AS-REP Roasting | 🧪 Zafiyet hazırlandı |
| Credential Access | T1003.001 LSASS Memory | 👁️ Sysmon EID 10 ile görünür |
| Command and Control | T1071.004 DNS | 👁️ Sysmon EID 22 + DNS sunucu logları |
| Execution | T1059.001 PowerShell | 👁️ Script Block Logging (4104) |

DNS tabanlı tehditlerin (tünelleme, DGA, fast flux) lab'da nasıl görünür kılındığı:

![DNS tabanlı tehdit tespiti](docs/images/dns-threat-detection.png)

---

## 🧩 Karşılaşılan sorunlar ve çözümler

| # | Katman | Sorun | Kök neden | Çözüm |
|---|---|---|---|---|
| 1 | pfSense | Kali DMZ'ye ulaşamıyor | Eksik WAN pass kuralı, "Block private networks" açık | Kural eklendi, ayar kapatıldı |
| 2 | pfSense | DMZ'ye planlanandan geniş erişim | Kuraldaki yazım hatası | Bağlantı testleriyle bulundu, düzeltildi |
| 3 | pfSense | Splunk webhook'u Shuffle'a ulaşmıyor | Segmentasyondaki varsayılan red | Port bazlı özel izin kuralı |
| 4 | pfSense | Otomatik engelleme kuralı etkisiz | İlk eşleşen kazanır; yeni kural listenin altına ekleniyor | En üstte sabit tek kural + REST API PATCH |
| 5 | Sysmon | Zafiyetli hesapların aktivitesi görünmüyor | SwiftOnSecurity dışlamaları | İlgili filtreler gevşetildi |
| 6 | Nginx / Splunk | SQLi payload'ı logda yok | `combined` formatı POST gövdesini içermiyor | Özel `log_format` + `rex` |
| 7 | Shuffle | JSON parse hatası | Gövdedeki `\x22` kaçış dizileri | Sanitize fonksiyonu |
| 8 | Shuffle | Windows alarmlarında IP doğrulanamıyor | `::ffff:` IPv4-mapped IPv6 formatı | Önek temizleme |
| 9 | Splunk | Recon alarmında false positive | Statik asset istekleri | Sorgu başında filtre |
| 10 | Splunk | `Once` + alan bazlı Suppress çalışmıyor | Seçenek kısıtı | `For each result` |
| 11 | Splunk | Meşru yönetici işlemi alarm tetikliyor | Kural kapsamı | İstisna listesi + gerekçe notu + gözden geçirme tarihi |
| 12 | Shuffle | Zincir beklenenden yavaş | AbuseIPDB sorgusu en yavaş adım | IP bazlı önbellek |

---

## 🧠 Mimari kararlar

**1 · Birleşik SOAR pipeline.** Wazuh'un yerleşik bildirim modülü doğrudan bir kanala daha hızlı mesaj atabiliyor. Ama bu yol Shuffle'ın dışında kaldığı için zenginleştirme, otomatik engelleme ve merkezi kayıt kayboluyor. Ölçülen gecikme farkı saniyenin küçük bir kesri olduğu için tüm alarmlar Shuffle üzerinden geçiriliyor.

**2 · Tek workflow, çok senaryo.** Her saldırı için ayrı playbook yerine tek webhook + Python ayrıştırıcı. Yeni bir alarm eklemek, Python'a bir `elif` dalı eklemek kadar basit.

**3 · Engellemeden önce doğrulama.** Otomatik engelleme yalnızca geçerli bir IPv4 adresinde yapılıyor. Gerçek bir ortamda bu adım itibar sorgusu ve düşük güvenli göstergeler için insan onayıyla genişletilmeli.

**4 · Saldırgan gerçekten dışarıda.** Kali, pfSense'in WAN tarafına konumlandırıldı. Böylece her saldırı firewall'dan geçiyor ve hem ağ hem uygulama katmanında iz bırakıyor.

**5 · İstisnalar belgelenmeli.** Her false positive istisnasına gerekçe ve gözden geçirme tarihi eklendi; belgelenmemiş istisna listeleri zamanla kör nokta yaratıyor.

---

## 📁 Repo yapısı

```
soc-home-lab/
├── README.md
├── LICENSE
├── docs/
│   ├── architecture.md              Segmentler, IP planı, log akışları, müdahale akışı
│   ├── 01-pfsense.md                Firewall kuralları, NAT, syslog, otomatik engelleme kuralı
│   ├── 02-wazuh-sysmon.md           Wazuh kurulumu, ajanlar, FIM, Sysmon, DNS görünürlüğü
│   ├── 03-active-directory.md       soc.local, zafiyetli hesaplar, GPO denetim ilkeleri
│   ├── 04-splunk.md                 Veri kaynakları, Nginx log_format, alarm yapılandırması
│   ├── 05-shuffle-soar.md           Workflow, webhook, kimlik bilgisi yönetimi, dayanıklılık
│   ├── 06-attack-simulation.md      3 case study: saldırı, tespit, müdahale, zorluklar
│   ├── 07-lessons-learned.md        12 sorun, kök nedenleri ve çözümleri
│   ├── Sunum-SOC-Case-Studies.pdf   Staj kapanış sunumu (3 case study + SOAR mimarisi)
│   ├── Splunk-SPL-Rehberi.pdf       49 sayfalık Türkçe SPL komut rehberi
│   └── images/                      Mimari şema ve lab ekran görüntüleri
├── detections/
│   └── splunk/
│       ├── case1_directory_scanning.spl
│       ├── case2_sqli_login.spl
│       └── case3_brute_force.spl
├── soar/
│   └── shuffle/
│       └── parser.py                Shuffle "Execute Python" adımı
└── tools/
    └── ioc-extractor/               PDF tehdit raporlarından IOC çıkaran Python aracı
```

---

## 📚 Ek çalışmalar

### 📊 [Sunum: SOC Mini Lab, Tespit ve Otomasyon](docs/Sunum-SOC-Case-Studies.pdf)
Staj kapanışında sunduğum 7 sayfalık sunum: ağ topolojisi ve log akışı, üç case study (SPL sorgusu, karşılaşılan zorluk, kanıt ekran görüntüleri) ve tek zincirli Shuffle workflow'u. Ekran görüntülerinde görünen parola karartılmıştır.

### 📘 [Splunk SPL Rehberi](docs/Splunk-SPL-Rehberi.pdf)
`search`'ten `tstats`, `map` ve `rest`'e kadar komutları örnek sorgu, ekran görüntüsü, best practice, sık yapılan hata ve performans ipucuyla anlatan **49 sayfalık Türkçe rehber**. Örnekler bu lab'ın Windows/Sysmon logları ve Splunk'ın herkese açık eğitim veri setiyle hazırlandı.

### 🐍 [IOC Extractor](tools/ioc-extractor/)
PDF tehdit istihbaratı raporlarından IP, domain ve hash çıkaran Python aracı: defanged göstergeleri (`1.2.3[.]4`, `hxxp`) normalleştiriyor, özel IP'leri eliyor, her göstergenin çevresindeki metni saklıyor ve bağlama göre güven puanı veriyor. CSV / JSON çıktı.

```bash
pip install -r tools/ioc-extractor/requirements.txt
python tools/ioc-extractor/ioc_extractor.py rapor.pdf -o iocs.csv
```

---

## 💼 Bu projede kullanılan yetkinlikler

| Alan | Somut kanıt |
|---|---|
| **SIEM / Detection Engineering** | 3 özel SPL tespiti; `dc()`, `rex`, `regex`, `bin`, `stats`; false positive ayarlama |
| **SOAR / Otomasyon** | Shuffle workflow'u, webhook entegrasyonu, Python ayrıştırıcı, REST API ile engelleme |
| **Uç nokta güvenliği** | Sysmon yapılandırması, Wazuh ajanları ve FIM, Windows Event ID analizi |
| **Kimlik güvenliği** | AD DS, Kerberos saldırı yüzeyi, GPO ile denetim ilkeleri |
| **Ağ güvenliği** | pfSense segmentasyonu, kural sırası, NAT, syslog |
| **Web güvenliği** | SQLi ve dizin taraması saldırıları, reverse proxy loglaması |
| **Sorun giderme** | 12 gerçek yapılandırma sorununun kök neden analizi |
| **Dokümantasyon** | Bu repo, 49 sayfalık SPL rehberi, staj sunumu |

---

## 🚀 Yol haritası

- [ ] AD CS şablon zafiyetinin (ESC1 benzeri) sömürülmesi ve tespiti
- [ ] Kerberoasting / AS-REP Roasting tespiti: 4769'da `0x17` (RC4) ve ön kimlik doğrulamasız 4768
- [ ] Juice Shop önüne WAF eklenip imza tabanlı tespitle karşılaştırılması
- [ ] Sabit eşikli alarmlara UEBA benzeri davranışsal temel çizgi
- [ ] Yansıyan XSS senaryosunun tespite bağlanması
- [ ] Gerçek dış IP'ler için AbuseIPDB / VirusTotal zenginleştirmesinin yeniden etkinleştirilmesi
- [ ] Lab VM'leri için yedekleme ve geri yükleme planı (RTO/RPO)

---

## ⚠️ Uyarı

Bu ortam tamamen izole bir **ev laboratuvarıdır**. Tüm IP adresleri özel ağ aralığındadır; zafiyetli yapılandırmalar eğitim amacıyla bilinçli olarak oluşturulmuştur. Buradaki saldırı tekniklerini yalnızca **izinli olduğunuz** sistemlerde kullanın.

---

## 👤 Yazar

**Fatih Kaya** · Bilgisayar Mühendisliği, Marmara Üniversitesi

[![Portfolio](https://img.shields.io/badge/Portfolio-fat1hkaya.github.io-34e3c9?style=flat)](https://fat1hkaya.github.io)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-fatihsec-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/fatihsec)
[![TryHackMe](https://img.shields.io/badge/TryHackMe-NullTraceX-212C42?logo=tryhackme&logoColor=white)](https://tryhackme.com/p/NullTraceX)

<sub>MIT License · Sorular ve geri bildirim için LinkedIn üzerinden ulaşabilirsiniz.</sub>
