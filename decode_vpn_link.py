import base64
import json
import zlib

vpn_link = ""

encoded = vpn_link.replace("vpn://", "")
encoded += '=' * (-len(encoded) % 4)

raw = base64.urlsafe_b64decode(encoded)


decompressed = zlib.decompress(raw[4:])
try:
    parsed = json.loads(decompressed)
    print(json.dumps(parsed, indent=2))
except:
    print(decompressed.decode(errors="ignore"))
