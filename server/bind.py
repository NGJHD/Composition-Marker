"""Tells run.bat which address to bind, and what to print for other computers.

    python -m server.bind host        -> the address for uvicorn --host
    python -m server.bind urls PORT   -> lines naming this PC's LAN addresses

run.bat cannot read config.json, so it asks here. Anything unreadable or
unrecognised falls back to 127.0.0.1: a typo in config.json must never be what
opens a child's work to the network. The application reports a broken
config.json itself, in words, on its first screen.
"""

from __future__ import annotations

import ipaddress
import socket
import sys

LOCAL = "127.0.0.1"


def host() -> str:
    try:
        from . import config
        value = str(config.load_config().get("server", {}).get("host") or LOCAL).strip()
        ipaddress.IPv4Address(value)
        return value
    except Exception:
        return LOCAL


def lan_addresses() -> list[str]:
    """This PC's IPv4 addresses, from its own name. Nothing is sent anywhere."""
    found = []
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except OSError:
        return found
    for info in infos:
        addr = info[4][0]
        ip = ipaddress.IPv4Address(addr)
        if ip.is_loopback or ip.is_link_local or addr in found:
            continue
        found.append(addr)
    return found


def main(argv: list[str]) -> int:
    if len(argv) > 1 and argv[1] == "urls":
        port = argv[2] if len(argv) > 2 else "8000"
        bound = host()
        if bound == LOCAL:
            return 0
        addrs = lan_addresses() if bound == "0.0.0.0" else [bound]
        print("   From another computer on this network, use:")
        print()
        for addr in addrs or ["<this PC's address>"]:
            print("       http://%s:%s" % (addr, port))
        print()
        print("   Anyone on this network can open it. If the other computer")
        print("   cannot connect, allow Python through Windows Firewall when it")
        print("   asks, and make sure this network is set to Private.")
        print()
        return 0
    print(host())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
