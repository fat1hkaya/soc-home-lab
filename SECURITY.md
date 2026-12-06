# Security Policy / Güvenlik Politikası

## Scope

This repository documents an **isolated home lab** built for learning and portfolio purposes. It is not production software and has no supported releases.

- All IP addresses, hostnames, user names and credentials in the docs, SPL searches and screenshots belong to a closed VMware lab network and are **not reachable from the internet**.
- Any sensitive values that appeared in the original material (e.g. passwords in screenshots) have been redacted.

## Reporting an issue

If you notice something that should not be public — a leftover credential, a real IP address, personal data — or a security problem in the code under `tools/` or `soar/`, please **do not open a public issue**. Contact me privately via [LinkedIn](https://www.linkedin.com/in/fatihsec) instead. I will review the report and remove or fix the content as soon as possible.

## Responsible use

The attack scenarios in this repo (directory scanning, SQL injection, RDP brute force) are documented **only to build and test detections**. Run them exclusively in environments you own or are explicitly authorized to test.

---

## Türkçe özet

- Bu repo öğrenme amaçlı, **izole bir ev laboratuvarını** belgeler; üretim yazılımı değildir.
- Dokümanlardaki IP, kullanıcı adı ve parolalar kapalı bir lab ağına aittir; hassas değerler karartılmıştır.
- Yayınlanmaması gereken bir bilgi ya da kodda güvenlik sorunu fark edersen **herkese açık issue açma**, [LinkedIn](https://www.linkedin.com/in/fatihsec) üzerinden özel olarak bildir.
- Saldırı senaryoları yalnızca tespit kuralı geliştirmek içindir; sadece sahibi olduğun veya izin aldığın ortamlarda dene.
