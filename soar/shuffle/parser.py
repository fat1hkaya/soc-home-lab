# Shuffle "Execute Python" adımı: Splunk alarmını ayrıştırır.
#
# Shuffle, `$exec` değişkenini webhook'tan gelen JSON gövdesiyle değiştirir.
# Bu dosya lab'daki kodun sadeleştirilmiş, 3 case study'ye özel halidir.
# Telegram mesajı ve pfSense istek gövdesi, sonraki HTTP adımlarında
# buradaki değişkenlerle oluşturulur.

import json
import re

raw_data = """$exec"""
data = json.loads(raw_data)
alert_name = data.get("search_name", "Bilinmeyen Alert")
result = data.get("result", {})

# Web loglarında `clientip`, Windows olaylarında `IpAddress` alanı gelir.
# Windows bu alanı IPv4-mapped IPv6 (::ffff:x.x.x.x) formatında yazabilir.
attacker_ip = (result.get("clientip") or result.get("IpAddress") or "").replace("::ffff:", "")
is_valid_ip = bool(re.match(r"^[0-9]{1,3}(\.[0-9]{1,3}){3}$", attacker_ip))
should_block, block_ip = False, ""

if "Scanning" in alert_name:
    mitre = "T1595.003 - Active Scanning"
    if is_valid_ip:
        should_block, block_ip = True, attacker_ip
elif "SQL Injection" in alert_name:
    mitre = "T1190 - Exploit Public-Facing Application"
    if is_valid_ip:
        should_block, block_ip = True, attacker_ip
elif "Brute Force" in alert_name:
    mitre = "T1110 - Brute Force"
    if is_valid_ip:
        should_block, block_ip = True, attacker_ip
else:
    mitre = "N/A"

print(json.dumps({
    "alert_name": alert_name,
    "attacker_ip": attacker_ip,
    "mitre": mitre,
    "should_block": should_block,
    "block_ip": block_ip,
}))
