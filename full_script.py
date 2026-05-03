import subprocess
import json
import base64
import zlib
import re


def parse_wg_show(output: str):
    """
    Парсит вывод команды:
    docker exec amnezia-awg wg show wg0

    Извлекает:
    - публичный ключ сервера
    - порт
    - obfuscation параметры (Amnezia)
    - список занятых IP
    """
    print("\n[+] Parsing wg show output...")

    data = {
        "server_public_key": None,
        "port": None,
        "obfs": {},
        "used_ips": set(),
    }

    for line in output.splitlines():
        line = line.strip()

        if line.startswith("public key:") and not data["server_public_key"]:
            data["server_public_key"] = line.split(":")[1].strip()
            print(f"[✓] Server public key: {data['server_public_key']}")

        elif line.startswith("listening port:"):
            data["port"] = int(line.split(":")[1].strip())
            print(f"[✓] Port: {data['port']}")

        elif "allowed ips:" in line:
            ip = line.split(":")[1].strip().split("/")[0]
            data["used_ips"].add(ip)

        elif re.match(r"^(jc|jmin|jmax|s1|s2|h1|h2|h3|h4):", line.lower()):
            k, v = line.split(":")
            data["obfs"][k.strip().capitalize()] = v.strip()

    print(f"[✓] Used IPs: {data['used_ips']}")
    print(f"[✓] Obfuscation params: {data['obfs']}")

    return data


def parse_subnet():
    """
    Читает wg0.conf внутри контейнера и извлекает subnet.

    Например:
    Address = 10.8.1.0/24

    -> возвращает:
    10.8.1.
    """
    print("\n[+] Parsing subnet from wg0.conf...")

    output = subprocess.check_output(
        "docker exec amnezia-awg cat /opt/amnezia/awg/wg0.conf",
        shell=True
    ).decode()

    match = re.search(r"Address\s*=\s*([0-9\.]+)/\d+", output)
    if not match:
        raise Exception("Subnet not found")

    base_ip = match.group(1)
    subnet = ".".join(base_ip.split(".")[:3]) + "."

    print(f"[✓] Subnet detected: {subnet}")

    return subnet


def allocate_ip(used_ips: set, subnet: str):
    """
    Выбирает первый свободный IP из пула.

    Пример:
    subnet = 10.8.1.
    -> перебирает 10.8.1.2 ... 10.8.1.254
    """
    print("\n[+] Allocating IP...")

    for i in range(2, 255):
        ip = f"{subnet}{i}"
        if ip not in used_ips:
            print(f"[✓] Allocated IP: {ip}")
            return ip

    raise Exception("IP pool exhausted")


def generate_vpn_link(
    client_private_key,
    client_public_key,
    preshared_key,
    client_ip,
    server_public_key,
    host,
    port,
    obfs
):
    """
    Генерирует vpn:// ссылку в формате Amnezia

    Включает:
    - WG конфиг
    - obfuscation параметры
    - метаданные контейнера
    """
    print("\n[+] Generating VPN link...")

    config = f"""[Interface]
Address = {client_ip}/32
DNS = 1.1.1.1, 1.0.0.1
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
        "dns1": "1.1.1.1",
        "dns2": "1.0.0.1",
        "hostName": host,
    }

    raw = json.dumps(data, separators=(",", ":")).encode()
    compressed = zlib.compress(raw)
    payload = b"\x00\x00\x00\x00" + compressed

    link = "vpn://" + base64.urlsafe_b64encode(payload).decode().rstrip("=")

    print("[✓] VPN link generated")

    return link


def create_peer(host: str):
    print("\n========== START ==========")

    print("\n[+] Getting wg state...")
    wg_output = subprocess.check_output(
        "docker exec amnezia-awg wg show wg0",
        shell=True
    ).decode()

    parsed = parse_wg_show(wg_output)

    subnet = parse_subnet()
    client_ip = allocate_ip(parsed["used_ips"], subnet)

    print("\n[+] Generating keys...")

    client_private = subprocess.check_output("wg genkey", shell=True).decode().strip()
    client_public = subprocess.check_output(
        f"echo {client_private} | wg pubkey",
        shell=True
    ).decode().strip()
    preshared = subprocess.check_output("wg genpsk", shell=True).decode().strip()

    print(f"[✓] Client private key: {client_private}")
    print(f"[✓] Client public key: {client_public}")
    print(f"[✓] PSK: {preshared}")

    # wg set использует bash-синтаксис <(...) для передачи PSK через process substitution,
    # поэтому требуется executable="/bin/bash". Раскомментировать после тестирования.
    # subprocess.run(
    #     f"docker exec amnezia-awg wg set wg0 peer {client_public} preshared-key <(echo {preshared}) allowed-ips {client_ip}/32",
    #     shell=True,
    #     executable="/bin/bash",
    #     check=True
    # )


    vpn_link = generate_vpn_link(
        client_private,
        client_public,
        preshared,
        client_ip,
        parsed["server_public_key"],
        host,
        parsed["port"],
        parsed["obfs"]
    )

    print("\n========== RESULT ==========")
    print(vpn_link)

    return vpn_link


if __name__ == "__main__":
    create_peer("45.155.55.97")