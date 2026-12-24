# Protocol: Orbbec "SL450 Communication Protocol" V1.0, section 4.
import argparse
import ipaddress
import socket
import sys
import time

SET_IP, CONNECT, REBOOT, SAVE = 0x0101, 0x0109, 0x010B, 0x010E
GET_IP, GET_SERIAL, GET_MODEL, GET_FW = 0x0201, 0x0209, 0x020A, 0x020B


def crc8(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc << 1 ^ 0x4D if crc & 0x80 else crc << 1) & 0xFF
    return crc


def frame(reg, data=b''):
    body = b'\x01\xfe\x01' + len(data).to_bytes(2, 'big') + reg.to_bytes(2, 'big') + b'\0\0' + data
    return body + bytes([crc8(body)])


def ask(sock, addr, reg, data=b'', tries=3):
    """The reply's data; None without a reply. Exits if the LiDAR refuses the command."""
    for _ in range(tries):
        try:
            sock.sendto(frame(reg, data), addr)
        except OSError:
            time.sleep(0.5)
            continue
        end = time.monotonic() + 1
        while time.monotonic() < end:
            try:
                msg, _src = sock.recvfrom(2048)
            except (socket.timeout, OSError):
                continue
            # scan data arrives on the same socket: keep only the reply to this command
            if len(msg) < 10 or msg[:2] != b'\x01\xfe' or int.from_bytes(msg[5:7], 'big') != reg:
                continue
            if crc8(msg[:-1]) != msg[-1]:
                continue
            if msg[7:9] != b'\x01\x00':
                sys.exit(f'The LiDAR refused command 0x{reg:04x}: response {msg[7:9].hex()}')
            return msg[9:-1]
    return None


def ip_bytes(ip):
    return ipaddress.IPv4Address(ip).packed[::-1]


def read_ip(sock, addr, tries=3):
    # the SL450 answers nothing before this command, also after a reboot
    if ask(sock, addr, CONNECT, bytes.fromhex('12345678'), tries=tries) is None:
        return None
    data = ask(sock, addr, GET_IP, tries=tries)
    return None if data is None else str(ipaddress.IPv4Address(data[::-1]))


def main():
    p = argparse.ArgumentParser(description="Read the SL450's address, or change it. Stop the driver first.")
    p.add_argument('--ip', default='192.168.1.100', help='its address now')
    p.add_argument('--port', type=int, default=2228)
    p.add_argument('--set', dest='new', help='its new address, 192.168.x.x: the SL450 refuses others')
    a = p.parse_args()
    old = (a.ip, a.port)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(0.2)
        now = read_ip(sock, old)
        if now is None:
            sys.exit(f'No reply from {a.ip}:{a.port}. Nothing was changed.')
        for name, reg in (('model', GET_MODEL), ('serial', GET_SERIAL), ('firmware', GET_FW)):
            text = (ask(sock, old, reg) or b'').split(b'\0')[0].decode('ascii', 'replace')
            print(f'{name}: {text}')
        print(f'address: {now}')
        if not a.new:
            return
        new = (str(ipaddress.IPv4Address(a.new)), a.port)
        # without a route to the new address the LiDAR could not be checked after the change
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(new)
            mine = probe.getsockname()[0]
        if mine.split('.')[:3] != new[0].split('.')[:3]:
            sys.exit(f'This computer has no address next to {new[0]}. Nothing was changed.')
        if ask(sock, old, SET_IP, ip_bytes(new[0])) is None:
            print('No reply to the change, checking both addresses')
        # the protocol does not say if the address changes at once or at the reboot: try both
        for reg, what in ((SAVE, 'saved to flash'), (REBOOT, 'rebooting')):
            for addr in (old, new):
                if ask(sock, addr, reg, tries=2) is not None:
                    print(what)
                    break
            else:
                print(f'NOT {what}: no reply')
        time.sleep(3)
        for _ in range(30):
            if read_ip(sock, new, tries=1) == new[0]:
                print(f'OK: the LiDAR is at {new[0]}')
                return
        where = read_ip(sock, old)
        sys.exit(f'FAIL: no LiDAR at {new[0]}' + (f', it is still at {where}' if where else ', nor at the old address'))


if __name__ == '__main__':
    main()
