#!/usr/bin/env python3
"""
IOC Extractor: PDF tehdit istihbaratı raporlarından IOC çıkarır.

- Defanged göstergeleri normalleştirir: 1.2.3[.]4, hxxp://, example(.)com
- IPv4, domain, MD5, SHA1, SHA256 çıkarır
- Özel / loopback / ayrılmış / multicast IP'leri eler
- Her IOC için çevresindeki metni (context window) saklar
- Bağlamdaki anahtar kelimelere göre basit bir güven puanı verir (High / Low)
- Tekrarları eler; her IOC için en yüksek puanlı bağlamı korur
- Çıktıyı CSV veya JSON olarak yazar

Kullanım:
    python ioc_extractor.py rapor.pdf -o iocs.csv
    python ioc_extractor.py rapor.pdf -o iocs.json --format json
    python ioc_extractor.py notlar.txt            # düz metin de kabul edilir

Sınırlamalar: Taranmış (görüntü tabanlı) PDF'lerde metin yoktur, OCR gerekir.
Regex tabanlı bir yaklaşım bazı kenar durumları kaçırabilir. Çıktı, savunma
sistemlerine uygulanmadan önce bir analist tarafından gözden geçirilmelidir.
"""

import argparse
import csv
import ipaddress
import json
import re
import sys
from pathlib import Path


def normalize_indicators(text):
    text = re.sub(r'\[\.\]', '.', text)
    text = re.sub(r'\(\.\)', '.', text)
    text = re.sub(r'\{.\}', '.', text)
    text = re.sub(r'hxxps', 'https', text, flags=re.IGNORECASE)
    text = re.sub(r'hxxp', 'http', text, flags=re.IGNORECASE)
    return text


def is_public_ip(ip_str):
    try:
        ip = ipaddress.ip_address(ip_str)
        return not (ip.is_private or ip.is_loopback or ip.is_reserved or ip.is_multicast)
    except ValueError:
        return False


def extract_context(text, start, end, window=40):
    start_idx = max(0, start - window)
    end_idx = min(len(text), end + window)
    return text[start_idx:end_idx].replace('\n', ' ').strip()


def score_confidence(context):
    high_confidence_keywords = ["malicious", "c2", "compromised", "botnet", "ransomware",
                                "apt", "phishing", "payload", "attacker"]
    context_lower = context.lower()
    for keyword in high_confidence_keywords:
        if keyword in context_lower:
            return "High"
    return "Low"


CONFIDENCE_RANK = {"Low": 0, "High": 1}


def parse_iocs_from_text(text):
    text = normalize_indicators(text)

    regex_patterns = {
        "IPv4": r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
        "Domain": r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+(?:com|net|org|info|biz|ru|cn|io|co|us)\b',
        "MD5": r'\b[a-fA-F0-9]{32}\b',
        "SHA1": r'\b[a-fA-F0-9]{40}\b',
        "SHA256": r'\b[a-fA-F0-9]{64}\b',
    }

    extracted = {}
    for ioc_type, pattern in regex_patterns.items():
        for match in re.finditer(pattern, text):
            value = match.group(0)
            if ioc_type == "IPv4" and not is_public_ip(value):
                continue
            if ioc_type in ("MD5", "SHA1", "SHA256"):
                value = value.lower()
            context = extract_context(text, match.start(), match.end())
            confidence = score_confidence(context)
            key = (ioc_type, value)
            current = extracted.get(key)
            if current is None or CONFIDENCE_RANK[confidence] > CONFIDENCE_RANK[current["confidence"]]:
                extracted[key] = {
                    "ioc": value,
                    "type": ioc_type,
                    "confidence": confidence,
                    "context": context,
                }
    return list(extracted.values())


def read_input(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        try:
            import pdfplumber
        except ImportError:
            sys.exit("pdfplumber gerekli: pip install pdfplumber")
        pages = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        text = "\n".join(pages)
        if not text.strip():
            print("Uyari: PDF'te metin bulunamadi (taranmis olabilir, OCR gerekir).", file=sys.stderr)
        return text
    return path.read_text(encoding="utf-8", errors="ignore")


def write_output(iocs, output, fmt):
    fields = ["ioc", "type", "confidence", "context"]
    if fmt == "json":
        data = json.dumps(iocs, ensure_ascii=False, indent=2)
        if output:
            Path(output).write_text(data, encoding="utf-8")
        else:
            print(data)
        return
    handle = open(output, "w", newline="", encoding="utf-8") if output else sys.stdout
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    writer.writerows(iocs)
    if output:
        handle.close()


def main():
    parser = argparse.ArgumentParser(description="PDF tehdit raporlarindan IOC cikarir.")
    parser.add_argument("input", help="PDF veya duz metin dosyasi")
    parser.add_argument("-o", "--output", help="Cikti dosyasi (verilmezse ekrana yazar)")
    parser.add_argument("--format", choices=["csv", "json"], default="csv")
    args = parser.parse_args()

    iocs = parse_iocs_from_text(read_input(args.input))
    iocs.sort(key=lambda i: (-CONFIDENCE_RANK[i["confidence"]], i["type"], i["ioc"]))
    write_output(iocs, args.output, args.format)
    print(f"{len(iocs)} IOC bulundu.", file=sys.stderr)


if __name__ == "__main__":
    main()
