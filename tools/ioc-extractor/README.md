# IOC Extractor

Tehdit istihbaratı sağlayıcıları kampanyaları genellikle uzun PDF raporları olarak yayımlar. İçindeki IOC'leri elle kopyalayıp SIEM veya SOAR'a girmek yavaş ve hataya açık. Bu araç, bir Threat Intelligence Platform'un (TIP) temel mantığının küçük ölçekli bir versiyonu.

## Özellikler

| Özellik | Açıklama |
|---|---|
| Metin çıkarma | `pdfplumber` ile sayfa sayfa metin |
| Defang normalleştirme | `1.2.3[.]4`, `example(.)com`, `{.}`, `hxxp(s)` |
| IOC türleri | IPv4, domain, MD5, SHA1, SHA256 |
| False positive filtresi | Özel, loopback, ayrılmış ve multicast IP'ler elenir; her oktet 0–255 aralığında doğrulanır |
| Context window | Her IOC'nin önündeki ve arkasındaki 40 karakter saklanır. Bir IP'nin raporda "C2 sunucusu" olarak mı, yoksa "meşru bulut IP örneği" olarak mı geçtiği buradan anlaşılır |
| Güven puanı | Admiralty Scale'den esinlenen basit mantık: bağlamda `malicious`, `c2`, `compromised` gibi ifadeler varsa **High**, yoksa **Low** |
| Tekilleştirme | Aynı IOC bir kez yazılır; en yüksek puanlı bağlam korunur |
| Çıktı | CSV veya JSON (SOAR API entegrasyonları için) |

## Kullanım

```bash
pip install -r requirements.txt
python ioc_extractor.py rapor.pdf -o iocs.csv
python ioc_extractor.py rapor.pdf --format json -o iocs.json
python ioc_extractor.py sample_report.txt          # kurgusal örnek
```

Örnek çıktı (`sample_report.txt`):

```
ioc,type,confidence,context
update-check.ru,Domain,High,...
45.33.32.156,IPv4,High,...
098f6bcd4621d373cade4e832627b4f6,MD5,High,...
9f86d081...0f00a08,SHA256,High,...
example.org,Domain,Low,...
8.8.8.8,IPv4,Low,...
```

`10.0.0.5` özel IP olduğu için listeye girmez.

## SOAR entegrasyon senaryosu

Çıktı doğrudan canlı ortama uygulanmamalı. Önerilen akış:

1. Araç IOC listesini üretir.
2. **High** puanlı göstergeler hızlı onay kuyruğuna, **Low** puanlılar ayrıntılı inceleme kuyruğuna gider.
3. Analist onayından sonra SOAR, göstergeleri engelleme listelerine dağıtır.

Regex tabanlı ayrıştırma hâlâ hatalı pozitif üretebildiği için tam otomatik engelleme risklidir.

## Sınırlamalar

- Taranmış (görüntü tabanlı) PDF'ler için OCR gerekir, kapsam dışı.
- Domain deseni yalnızca listelenen TLD'leri tanır.
- Yaratıcı şekilde gizlenmiş IOC'ler kaçabilir.
- URL ve e-posta adresi çıkarımı henüz yok.

## Not

`normalize_indicators`, `is_public_ip`, `extract_context`, `score_confidence` fonksiyonları ve regex desenleri orijinal çalışmadan alındı ([kod parçası](code-snippet-original.png)). Tekilleştirme, dosya okuma, CSV/JSON çıktısı ve komut satırı arayüzü bu repo için tamamlandı ve örnek dosyayla test edildi.
