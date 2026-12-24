"""lidar_ip.py against a fake SL450 that, like ours, ignores everything before "connect" and moves only at a reboot."""
import pathlib
import socket
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent / 'home/jetson'))
import lidar_ip as L

OLD, NEW = '192.168.1.100', '192.168.213.100'


class Fake:
    """The LiDAR, the script's socket and its clock in one."""

    def __init__(self, saves=True, jetson='192.168.213.10'):
        self.ip = self.flash = self.pending = OLD
        self.saves, self.jetson = saves, jetson
        self.connected, self.inbox, self.now, self.sent = False, [], 0.0, []

    def socket(self, *_):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def settimeout(self, _):
        pass

    def connect(self, _):
        pass

    def getsockname(self):
        return self.jetson, 40000

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def recvfrom(self, _):
        if not self.inbox:
            self.now += 0.2
            raise socket.timeout
        return self.inbox.pop(0), (self.ip, 2228)

    def sendto(self, msg, addr):
        assert L.crc8(msg[:-1]) == msg[-1]
        reg = int.from_bytes(msg[5:7], 'big')
        self.sent.append(reg)
        if addr[0] != self.ip:
            return
        self.connected |= reg == L.CONNECT
        if not self.connected:
            return
        code, data = b'\1\0', b''
        if reg == L.SET_IP:
            new = '.'.join(map(str, msg[9:13][::-1]))
            if new.startswith('192.168.'):
                self.pending = new
            else:
                code = b'\1\1'
        elif reg == L.SAVE and self.saves:
            self.flash = self.pending
        elif reg == L.GET_IP:
            data = L.ip_bytes(self.ip)
        elif reg >= 0x0200:
            data = b'SL450'.ljust(16, b'\0')
        body = b'\1\xfe\1' + len(data).to_bytes(2, 'big') + msg[5:7] + code + data
        self.inbox += [b'\x4d\x53\x02\xf4' + bytes(300), body + bytes([L.crc8(body)])]
        if reg == L.REBOOT:
            self.ip, self.connected = self.flash, False


def run(monkeypatch, lidar, *args):
    monkeypatch.setattr(L.socket, 'socket', lidar.socket)
    monkeypatch.setattr(L, 'time', lidar)
    monkeypatch.setattr(sys, 'argv', ['lidar_ip.py', *args])
    L.main()


@pytest.mark.parametrize('made, documented', [
    (L.frame(L.SET_IP, L.ip_bytes('192.168.1.10')), '01 FE 01 00 04 01 01 00 00 0A 01 A8 C0 9F'),
    (L.frame(L.CONNECT, bytes.fromhex('12345678')), '01 FE 01 00 04 01 09 00 00 12 34 56 78 84'),
    (L.frame(L.SAVE), '01 FE 01 00 00 01 0E 00 00 F5'),
    (L.frame(L.REBOOT), '01 FE 01 00 00 01 0B 00 00 EB'),
])
def test_frames_as_in_orbbecs_document(made, documented):
    assert made == bytes.fromhex(documented)


def test_reading_changes_nothing(monkeypatch, capsys):
    lidar = Fake()
    run(monkeypatch, lidar)
    assert f'address: {OLD}' in capsys.readouterr().out
    assert not {L.SET_IP, L.SAVE, L.REBOOT} & set(lidar.sent)


def test_moves_and_stays_after_a_power_cycle(monkeypatch, capsys):
    lidar = Fake()
    run(monkeypatch, lidar, '--set', NEW)
    assert lidar.flash == NEW
    assert f'OK: the LiDAR is at {NEW}' in capsys.readouterr().out


@pytest.mark.parametrize('lidar, args, says', [
    (Fake(saves=False), ['--set', NEW], f'still at {OLD}'),
    (Fake(jetson='192.168.213.10'), ['--set', '198.18.0.100'], 'no address next to'),
    (Fake(jetson='198.18.0.10'), ['--set', '198.18.0.100'], 'refused command 0x0101'),
    (Fake(), ['--ip', '192.168.1.7'], 'No reply'),
])
def test_failures_say_so_and_leave_the_address(monkeypatch, lidar, args, says):
    with pytest.raises(SystemExit, match=says):
        run(monkeypatch, lidar, *args)
    assert lidar.ip == OLD
