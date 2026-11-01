# 03 · Active Directory: Kasıtlı Zafiyetli Domain

> Bu domain güvenli olsun diye değil, **bilinen AD saldırılarını üretip gözlemlemek** için kuruldu. Buradaki yapılandırmaları gerçek bir ortamda kullanmayın.

## Temel kurulum

- Windows Server 2022 + AD DS + DNS rolleri, domain: `soc.local`
- Domain adı bilinçli olarak kısa seçildi; SPL sorgularında ve Sysmon kurallarında sürekli referans alınıyor
- Windows 11 istemci, pfSense üzerinden DNS yönlendirmesiyle domain'e dahil edildi ve düşük yetkili bir kullanıcı atandı

## Kasıtlı zafiyetler

| Zafiyet | Yapılandırma | Hedeflenen saldırı |
|---|---|---|
| Kerberoasting | SPN atanmış, zayıf parolalı servis hesabı `svc_sql` (`MSSQLSvc/winsrv.soc.local:1443`) | TGS biletinin çevrimdışı kırılması |
| AS-REP Roasting | Kerberos ön kimlik doğrulaması kapalı bir hesap | AS-REP yanıtının çevrimdışı kırılması |
| AD CS | Düşük yetkili kullanıcıya fazla talep hakkı veren sertifika şablonu | Şablon kötüye kullanımıyla yetki yükseltme (henüz sömürülmedi, belgelendi) |
| Parola politikası | Fine-Grained Password Policy bilinçli olarak uygulanmadı | Servis hesabının yalnızca varsayılan domain politikasıyla korunması |

![svc_sql SPN yapılandırması](images/ad-kerberoast-spn.png)

## Denetim ilkeleri (GPO)

Windows'un varsayılan denetim ilkesi kritik olayların çoğunu kaydetmiyor. Domain Controller üzerinde **Advanced Audit Policy Configuration** ile şunlar tüm domain'e zorunlu kılındı:

| Ayar | Event ID |
|---|---|
| Başarılı / başarısız oturum açma | 4624, 4625 |
| Süreç oluşturma (komut satırı dahil) | 4688 |
| PowerShell Script Block Logging | 4104 |

## Tespit için ilgili olaylar

| Saldırı | İzlenecek işaret |
|---|---|
| Brute force | Kısa sürede çok sayıda 4625, ardından aynı hesap için 4624 ([case 3](06-attack-simulation.md#case-study-3-rdp-brute-force-t1110)) |
| Kerberoasting | 4769'da `Ticket Encryption Type = 0x17` (RC4) ve SPN'li hesap |
| AS-REP Roasting | Ön kimlik doğrulaması olmadan verilen 4768 |
| DCSync | Sıradan bir hesabın `DS-Replication-Get-Changes` hakkını kullandığı 4662 |
| Kimlik bilgisi dökme | Sysmon Event ID 10, hedef `lsass.exe` |
