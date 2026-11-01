# 07 · Öğrenilenler ve Mimari Kararlar

## Sorun → çözüm özeti

| # | Katman | Sorun | Kök neden | Çözüm |
|---|---|---|---|---|
| 1 | pfSense | Kali DMZ'ye ulaşamıyor | Eksik WAN pass kuralı, "Block private networks" açık | Kural eklendi, ayar kapatıldı |
| 2 | pfSense | DMZ'ye planlanandan geniş erişim | Kuraldaki yazım hatası | Bağlantı testleriyle bulundu, düzeltildi |
| 3 | pfSense | Splunk webhook'u Shuffle'a ulaşmıyor | Segmentasyondaki varsayılan red kuralı | Port bazlı özel izin kuralı |
| 4 | pfSense | Otomatik engelleme kuralı etkisiz | İlk eşleşen kazanır; yeni kural listenin altına ekleniyor | En üstte sabit tek kural + REST API PATCH |
| 5 | Sysmon | Zafiyetli hesapların aktivitesi görünmüyor | SwiftOnSecurity yapılandırmasındaki dışlamalar | İlgili filtreler gevşetildi |
| 6 | Nginx / Splunk | SQLi payload'ı logda yok | `combined` formatı POST gövdesini içermiyor | Özel `log_format` + `rex` |
| 7 | Shuffle | JSON parse hatası | Gövdedeki `\x22` kaçış dizileri | Sanitize fonksiyonu |
| 8 | Shuffle | Windows alarmlarında IP doğrulanamıyor | `::ffff:` IPv4-mapped IPv6 formatı | Önek temizleme |
| 9 | Splunk | Recon alarmında false positive | Statik asset istekleri | Sorgu başında filtre |
| 10 | Splunk | `Once` + alan bazlı Suppress çalışmıyor | Seçenek kısıtı | `For each result` |
| 11 | Splunk | Meşru yönetici işlemi alarm tetikliyor | Kural kapsamı | İstisna listesi + gerekçe notu + gözden geçirme tarihi |
| 12 | Shuffle | Zincir beklenenden yavaş | AbuseIPDB sorgusu en yavaş adım | IP bazlı önbellek |

## Mimari kararlar

**Birleşik SOAR pipeline.** Wazuh'un yerleşik bildirimi daha hızlı olsa da tüm alarmlar Shuffle'dan geçiriliyor. Gecikme farkı saniyenin küçük bir kesri; buna karşılık zenginleştirme, otomatik engelleme ve merkezi kayıt kazanılıyor.

**Tek bir merkezi workflow.** Üç senaryo için ayrı playbook yerine tek bir webhook + Python ayrıştırıcı kullanılıyor. Yeni bir alarm eklemek, Python'a bir `elif` dalı eklemek kadar basit.

**Engellemeden önce doğrulama.** Otomatik engelleme yalnızca IP geçerli bir IPv4 adresi olduğunda yapılıyor. Gerçek bir ortamda bu adım itibar sorgusu ve düşük güvenli göstergeler için insan onayıyla genişletilmeli.

**İstisnalar belgelenmeli.** Her false positive istisnasına kısa bir gerekçe ve gözden geçirme tarihi eklendi. Belgelenmemiş istisna listeleri zamanla kör nokta oluşturuyor.

## Felaket kurtarma açısından

Tespit ve otomasyon katmanı, altındaki altyapı kaybolursa işe yaramaz. Lab için çıkarılan notlar:

- Gerçek bir ortamda bu bileşenlerin RTO/RPO hedefleri kritikliğe göre belirlenmeli.
- Fidye yazılımı yedekleri de hedefler; değiştirilemez (immutable) yedek ve 3-2-1 kuralı gerekli.
- Ev lab'ında gerçek bir off-site kopya pratik değil; bu bilinen bir sınırlama.
