import json
import base64
import zlib


def generate_vpn_link(
    client_private_key: str,
    client_public_key: str,
    preshared_key: str,
    client_ip: str,
    server_public_key: str,
    host: str,
    port: int,
    dns1="1.1.1.1",
    dns2="1.0.0.1",
):
    obfs = {
        "Jc": "2",
        "Jmin": "10",
        "Jmax": "50",
        "S1": "31",
        "S2": "86",
        "H1": "375988411",
        "H2": "157190645",
        "H3": "935149959",
        "H4": "29598573",
    }

    config = f"""[Interface]
Address = {client_ip}/32
DNS = {dns1}, {dns2}
PrivateKey = {client_private_key}
Jc = {obfs["Jc"]}
Jmin = {obfs["Jmin"]}
Jmax = {obfs["Jmax"]}
S1 = {obfs["S1"]}
S2 = {obfs["S2"]}
H1 = {obfs["H1"]}
H2 = {obfs["H2"]}
H3 = {obfs["H3"]}
H4 = {obfs["H4"]}

[Peer]
PublicKey = {server_public_key}
PresharedKey = {preshared_key}
AllowedIPs = 0.0.0.0/0, ::/0
Endpoint = {host}:{port}
PersistentKeepalive = 25
"""

    last_config = {
        **obfs,
        "allowed_ips": ["0.0.0.0/0", "::/0"],
        "clientId": client_public_key,
        "client_ip": client_ip,
        "client_priv_key": client_private_key,
        "client_pub_key": client_public_key,
        "config": config,
        "hostName": host,
        "mtu": "1376",
        "persistent_keep_alive": "25",
        "port": port,
        "psk_key": preshared_key,
        "server_pub_key": server_public_key,
    }

    data = {
        "containers": [
            {
                "awg": {
                    **obfs,
                    "last_config": json.dumps(last_config, indent=4),
                    "port": str(port),
                    "transport_proto": "udp",
                },
                "container": "amnezia-awg",
            }
        ],
        "defaultContainer": "amnezia-awg",
        "description": "My VPN",
        "dns1": dns1,
        "dns2": dns2,
        "hostName": host,
    }

    raw = json.dumps(data, separators=(",", ":")).encode()
    compressed = zlib.compress(raw)
    payload = b"\x00\x00\x00\x00" + compressed
    encoded = base64.urlsafe_b64encode(payload).decode().rstrip("=")

    return "vpn://" + encoded


vpn_link = generate_vpn_link(
    client_private_key="",
    client_public_key="",
    preshared_key="",
    client_ip="",
    server_public_key="",
    host="",
    port=48395,
)

print(vpn_link)