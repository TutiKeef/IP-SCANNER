#!/usr/bin/env python3
"""
simple_ping_ips.py
Varre uma /24 (ex.: 192.168.1.0/24) detectando IPs que respondem a ping.
Foco: simplicidade e legibilidade.
"""

import socket
import ipaddress
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

# ------------- helpers -------------
def get_local_ipv4():
    """Descobre o IP local da interface que conecta à internet (não envia dados)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = None
    finally:
        s.close()
    return ip

def infer_cidr_default(ip):
    """Assume /24 a partir do IP detectado (ex: 192.168.1.34 -> 192.168.1.0/24)."""
    return str(ipaddress.ip_network(ip + "/24", strict=False))

# ------------- ping (cross-platform) -------------
def ping_once(ip, timeout_ms=500):
    """
    Executa um ping simples:
    - Windows: ping -n 1 -w timeout_ms
    - Unix: ping -c 1 -W timeout_seconds
    Retorna True se o host respondeu.
    """
    system = platform.system()
    if system == "Windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), str(ip)]
    else:
        # Linux/macOS: convert ms -> seconds with min 1
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(timeout_ms/1000))), str(ip)]
    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0
    except Exception:
        return False

# ------------- ping sweep simple -------------
def simple_ping_sweep(network_cidr, max_workers=100, timeout_ms=300):
    """
    Varre todos os hosts da rede (network_cidr) em paralelo e
    retorna uma lista ordenada de IPs que responderam.
    """
    net = ipaddress.ip_network(network_cidr, strict=False)
    alive = []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(ping_once, str(ip), timeout_ms): ip for ip in net.hosts()}
        for fut in as_completed(futures):
            ip = futures[fut]
            try:
                if fut.result():
                    alive.append(str(ip))
            except Exception:
                pass
    # ordena por octeto para saída legível
    return sorted(alive, key=lambda x: list(map(int, x.split('.'))))

# ------------- uso principal -------------
if __name__ == "__main__":
    local_ip = get_local_ipv4()
    if not local_ip:
        print("Não consegui detectar IP local automaticamente. Você pode passar a CIDR manualmente.")
        # Exemplo de como chamar se quiser manual:
        # network = "192.168.1.0/24"
    else:
        network = infer_cidr_default(local_ip)
        print(f"Rede detectada: {network}")
        print("Fazendo ping sweep (pode demorar alguns segundos)...")
        alive_hosts = simple_ping_sweep(network_cidr=network, max_workers=120, timeout_ms=300)
        print(f"\nHosts respondendo ({len(alive_hosts)}):")
        for ip in alive_hosts:
            print(ip)
