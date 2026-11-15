#!/usr/bin/env python3
"""Observe request envelopes on an isolated native routing fixture's loopback."""

import hashlib
import json
import socket
import struct
import time


def route_payloads(capture, deadline):
    pending = {}
    while time.monotonic() < deadline:
        try:
            packet, meta = capture.recvfrom(131072)
        except TimeoutError:
            continue
        # Linux reports loopback packets in both directions. Ignore duplicates
        # and every interface, IP address, port and protocol outside Valhalla.
        if meta[2] != socket.PACKET_OUTGOING or len(packet) < 54 or packet[12:14] != b"\x08\x00":
            continue
        ip = packet[14:]
        if ip[9] != 6 or ip[12:20] != b"\x7f\x00\x00\x01" * 2:
            continue
        tcp = ip[(ip[0] & 15) * 4:struct.unpack_from("!H", ip, 2)[0]]
        if len(tcp) < 20 or int.from_bytes(tcp[2:4], "big") != 8002:
            continue
        (port, _, seq) = struct.unpack_from("!HHI", tcp)
        payload = tcp[(tcp[12] >> 4) * 4:]
        if not payload:
            continue
        if payload.startswith(b"POST /route HTTP/"):
            pending[port] = (seq, b"")
        if port not in pending:
            continue
        expected, raw = pending[port]
        if seq != expected or len(raw) + len(payload) > 65536:
            del pending[port]
            continue
        raw += payload
        headers, separator, body = raw.partition(b"\r\n\r\n")
        if separator:
            lengths = [h[15:].strip() for h in headers.split(b"\r\n") if h.lower().startswith(b"content-length:")]
            if len(lengths) != 1 or not lengths[0].isdigit() or int(lengths[0]) > 32768:
                del pending[port]
                continue
            if len(body) >= int(lengths[0]):
                del pending[port]
                yield body[:int(lengths[0])]
                continue
        pending[port] = (seq + len(payload), raw)


def main():
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as capture:
        capture.bind(("lo", 0))
        capture.settimeout(0.4)
        print('{"ready":true}', flush=True)
        for body in route_payloads(capture, time.monotonic() + 120):
            try:
                value = json.loads(body)
            except (ValueError, UnicodeError):
                print('{"decoded":false}', flush=True)
                continue
            if not isinstance(value, dict):
                raise ValueError("native route request is not a JSON object")
            print(json.dumps({
                "keys": sorted(value),
                "costing": value.get("costing"),
                "override_seen": any(s in body for s in (
                    b"XC022", b"9007199254740993", b"__proto__", b"speed_override", b"constructor",
                )),
                "body_sha256": hashlib.sha256(body).hexdigest(),
            }), flush=True)


if __name__ == "__main__":
    main()
