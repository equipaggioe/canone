r"""Print the addresses the TCP proxy of the provider reaches the machine from, one per line.

    sudo python3 proxies.py [--seconds 6]

It prints the address of each TCP connection to 80 or 443 that opens with a PROXY header in those
seconds: the proxy checks the machine every few seconds with a LOCAL one, with nobody visiting, and
each region of the provider from its own address. With nothing on 443 it listens there; with Caddy
on 443 it reads the packets that reach the machine, and Caddy goes on serving. Nothing printed, no
proxy reached the machine.

From canone: plataformas/nat.md, «Caddy».
"""

import argparse
import errno
import ipaddress
import socket
import struct
import time

PORT = 443
PORTS = {80, PORT}
# The PROXY protocol, v2 and v1: https://www.haproxy.org/download/2.9/doc/proxy-protocol.txt
SIGNATURE = b"\r\n\r\n\x00\r\nQUIT\n"
TEXT = b"PROXY "
# linux/if_ether.h and linux/if_packet.h.
ETH_P_ALL = 0x0003
ETH_P_IP = 0x0800
ETH_P_IPV6 = 0x86DD
PACKET_HOST = 0
TCP = 6

Address = ipaddress.IPv4Address | ipaddress.IPv6Address


def order(found: Address) -> tuple[int, Address]:
    """Sort IPv4 before IPv6: the two do not compare."""
    return found.version, found


def address(found: Address) -> Address:
    """Return the IPv4 inside an IPv4-mapped IPv6 address, or the address."""
    if isinstance(found, ipaddress.IPv6Address) and found.ipv4_mapped:
        return found.ipv4_mapped
    return found


def opens_with_header(start: bytes) -> bool:
    """Return whether the first bytes of a connection are a PROXY header, v2 or v1."""
    return start.startswith((SIGNATURE, TEXT))


def bind() -> socket.socket | None:
    """Return a socket listening on 443, IPv6 and IPv4, or None if 443 is taken."""
    for family, host in ((socket.AF_INET6, "::"), (socket.AF_INET, "0.0.0.0")):
        try:
            listener = socket.socket(family, socket.SOCK_STREAM)
        except OSError:
            continue
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6:
            listener.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        try:
            listener.bind((host, PORT))
        except OSError as error:
            listener.close()
            if error.errno == errno.EADDRINUSE:
                return None
            continue
        listener.listen()
        return listener
    raise SystemExit(f"Cannot listen on {PORT}.")


def first_bytes(connection: socket.socket) -> bytes:
    """Return the first bytes of a connection, as many as the v2 signature, or fewer."""
    connection.settimeout(2)
    start = b""
    try:
        while len(start) < len(SIGNATURE):
            chunk = connection.recv(len(SIGNATURE) - len(start))
            if not chunk:
                break
            start += chunk
    except OSError:
        pass
    return start


def listen(listener: socket.socket, seconds: float) -> set[Address]:
    """Return the addresses that open a connection with a PROXY header for those seconds."""
    found: set[Address] = set()
    end = time.monotonic() + seconds
    with listener:
        while (left := end - time.monotonic()) > 0:
            listener.settimeout(left)
            try:
                connection, peer = listener.accept()
            except TimeoutError:
                break
            with connection:
                if opens_with_header(first_bytes(connection)):
                    found.add(address(ipaddress.ip_address(peer[0])))
    return found


def segment(protocol: int, packet: bytes) -> tuple[Address, int, bytes] | None:
    """Return the source, the destination port and the payload of a TCP packet, or None.

    `packet` starts at the IP header. An IPv6 packet with extension headers is skipped.
    """
    if protocol == ETH_P_IP and len(packet) >= 20:
        if packet[9] != TCP:
            return None
        source: Address = ipaddress.IPv4Address(packet[12:16])
        tcp = packet[(packet[0] & 0x0F) * 4 : struct.unpack("!H", packet[2:4])[0]]
    elif protocol == ETH_P_IPV6 and len(packet) >= 40:
        if packet[6] != TCP:
            return None
        source = ipaddress.IPv6Address(packet[8:24])
        tcp = packet[40 : 40 + struct.unpack("!H", packet[4:6])[0]]
    else:
        return None
    if len(tcp) < 20:
        return None
    return address(source), struct.unpack("!H", tcp[2:4])[0], tcp[(tcp[12] >> 4) * 4 :]


def sniff(seconds: float) -> set[Address]:
    """Return the sources of the packets to 80 or 443 that open with a PROXY header."""
    found: set[Address] = set()
    end = time.monotonic() + seconds
    # Without the link header: each packet starts at its IP header.
    with socket.socket(
        socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(ETH_P_ALL)
    ) as raw:
        while (left := end - time.monotonic()) > 0:
            raw.settimeout(left)
            try:
                packet, (_, protocol, kind, *_) = raw.recvfrom(65535)
            except TimeoutError:
                break
            # Only what reaches the machine: on the loopback each packet also shows going out.
            if kind != PACKET_HOST:
                continue
            parts = segment(protocol, packet)
            if parts is not None and parts[1] in PORTS and opens_with_header(parts[2]):
                found.add(parts[0])
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--seconds", type=float, default=6, help="how long to wait for the proxy"
    )
    arguments = parser.parse_args()
    listener = bind()
    if listener is not None:
        found = listen(listener, arguments.seconds)
    else:
        found = sniff(arguments.seconds)
    for each in sorted(found, key=order):
        print(each)


if __name__ == "__main__":
    main()
