"""Simulator stand-in for the car's joy_node: publishes /joy from the gamepad datagrams scripts/sim/joy_bridge.py sends from the host."""
from __future__ import annotations

import socket

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Joy

from polimi_sim_bringup.joy_packet import decode


class JoyUdp(Node):

    def __init__(self) -> None:
        super().__init__('joy_udp')
        port = self.declare_parameter('port', 8770).value
        self._pub = self.create_publisher(Joy, 'joy', 10)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # 0.0.0.0: Docker delivers the host's 127.0.0.1 datagrams from its gateway, not from loopback.
        self._sock.bind(('0.0.0.0', port))
        self._sock.setblocking(False)
        self.create_timer(0.005, self._drain)
        self.get_logger().info(f'/joy from UDP port {port}: run make joy on the host')

    def _drain(self) -> None:
        # One /joy per datagram and nothing in between: when the host stops sending, /joy stops, as joy_node's
        # does when the pad is lost, so joy_shaper goes quiet and the mux drops the gamepad after 0.2 s.
        while True:
            try:
                data = self._sock.recv(4096)
            except BlockingIOError:
                return
            try:
                axes, buttons = decode(data)
            except ValueError as ex:
                self.get_logger().warn(f'dropped a datagram: {ex}', throttle_duration_sec=1.0)
                continue
            msg = Joy()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = 'joy'
            msg.axes = axes
            msg.buttons = buttons
            self._pub.publish(msg)


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = JoyUdp()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()  # no rclpy.shutdown(): after a signal the context is already down
