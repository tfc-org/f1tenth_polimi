#!/usr/bin/python3
"""Sends the Xbox 360 "player LED" command to a gamepad: gamepad_wake.py /dev/bus/usb/BBB/DDD (99-gamepad.rules runs it).

Our 8BitDo's dongle sends no buttons until it gets this command, and NVIDIA's xpad is built without
CONFIG_JOYSTICK_XPAD_LEDS, so it never sends it."""
import array
import fcntl
import os
import struct
import sys

INTERFACE = 0
LED_ENDPOINT = 0x05
LED_COMMAND = array.array('B', [0x01, 0x03, 0x06])
TIMEOUT_MS = 1000

# linux/usbdevice_fs.h
DISCONNECT_CLAIM = 0x8108551B
BULK = 0xC0185502
RELEASE = 0x80045510
IOCTL = 0xC0105512
CONNECT = 0x5517

usb = os.open(sys.argv[1], os.O_RDWR)
# Takes the interface from xpad if it has it already; at the first connection after a boot it may not.
fcntl.ioctl(usb, DISCONNECT_CLAIM, struct.pack('II256x', INTERFACE, 0))
try:
    # array, not ctypes: udev forbids the executable memory ctypes can ask for.
    address, length = LED_COMMAND.buffer_info()
    fcntl.ioctl(usb, BULK, struct.pack('III4xP', LED_ENDPOINT, length, TIMEOUT_MS, address))
finally:
    fcntl.ioctl(usb, RELEASE, struct.pack('I', INTERFACE))
    fcntl.ioctl(usb, IOCTL, struct.pack('iiP', INTERFACE, CONNECT, 0))
