import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid


class InitialSpin(Node):
    def __init__(self) -> None:
        super().__init__('initial_spin')

        self.declare_parameter('cmd_vel_topic', '/cmd_vel')
        self.declare_parameter('angle_deg', 90.0)
        self.declare_parameter('angular_speed', 0.5)
        self.declare_parameter('pause_sec', 0.2)
        self.declare_parameter('start_delay_sec', 1.0)
        self.declare_parameter('return_to_start', True)
        self.declare_parameter('publish_rate_hz', 20.0)
        self.declare_parameter('wait_for_map', False)
        self.declare_parameter('map_topic', '/map')
        self.declare_parameter('wait_timeout_sec', 0.0)
        self.declare_parameter('forward_distance_m', 0.0)
        self.declare_parameter('linear_speed', 0.2)
        self.declare_parameter('forward_pause_sec', 0.2)

        cmd_vel_topic = self.get_parameter('cmd_vel_topic').value
        self._angle_deg = float(self.get_parameter('angle_deg').value)
        self._angular_speed = float(self.get_parameter('angular_speed').value)
        self._pause_sec = float(self.get_parameter('pause_sec').value)
        self._start_delay_sec = float(self.get_parameter('start_delay_sec').value)
        self._return_to_start = bool(self.get_parameter('return_to_start').value)
        self._wait_for_map = bool(self.get_parameter('wait_for_map').value)
        self._map_topic = self.get_parameter('map_topic').value
        self._wait_timeout_sec = float(self.get_parameter('wait_timeout_sec').value)
        self._forward_distance = float(self.get_parameter('forward_distance_m').value)
        self._linear_speed = float(self.get_parameter('linear_speed').value)
        self._forward_pause_sec = float(self.get_parameter('forward_pause_sec').value)
        publish_rate_hz = float(self.get_parameter('publish_rate_hz').value)

        if self._angular_speed == 0.0:
            raise ValueError('angular_speed must be non-zero')

        self._publisher = self.create_publisher(Twist, cmd_vel_topic, 10)

        angle_rad = math.radians(self._angle_deg)
        if self._return_to_start:
            self._angles = [-angle_rad, 2.0 * angle_rad, -angle_rad]
        else:
            self._angles = [-angle_rad, angle_rad]

        self._segment_index = 0
        self._segment_start_time = None
        self._pause_start_time = None
        self._phase = 'spin'
        self._forward_start_time = None
        self._forward_pause_start_time = None
        if abs(self._forward_distance) > 0.0:
            self._phase = 'forward'
            if self._linear_speed == 0.0:
                self.get_logger().warn('linear_speed is 0.0; skipping forward motion')
                self._phase = 'spin'
        self._start_time = None
        self._done = False
        self._map_ready = not self._wait_for_map
        self._wait_start_monotonic = time.monotonic()
        self._last_wait_log = 0.0

        if self._wait_for_map:
            map_qos = QoSProfile(
                depth=1,
                history=QoSHistoryPolicy.KEEP_LAST,
                reliability=QoSReliabilityPolicy.RELIABLE,
                durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
            )
            self._map_sub = self.create_subscription(
                OccupancyGrid, self._map_topic, self._on_map, map_qos
            )
            self.get_logger().info(f'Waiting for map on {self._map_topic} before spinning.')

        period = 1.0 / publish_rate_hz if publish_rate_hz > 0.0 else 0.05
        self._timer = self.create_timer(period, self._on_timer)

        self.get_logger().info(
            f'Initial spin starting: angle_deg={self._angle_deg}, '
            f'angular_speed={self._angular_speed}, return_to_start={self._return_to_start}'
        )

    def _on_map(self, _msg: OccupancyGrid) -> None:
        if self._map_ready:
            return
        self._map_ready = True
        self.get_logger().info('Map received. Starting initial spin.')

    def _publish_twist(self, angular_z: float) -> None:
        msg = Twist()
        msg.angular.z = angular_z
        self._publisher.publish(msg)

    def _publish_linear(self, linear_x: float) -> None:
        msg = Twist()
        msg.linear.x = linear_x
        self._publisher.publish(msg)

    def _finish(self) -> None:
        if self._done:
            return
        self._done = True
        self._publish_twist(0.0)
        self.get_logger().info('Initial spin complete. Exiting.')
        self.destroy_node()
        rclpy.shutdown()

    def _on_timer(self) -> None:
        if self._done:
            return

        if not self._map_ready:
            if self._wait_timeout_sec > 0.0:
                elapsed = time.monotonic() - self._wait_start_monotonic
                if elapsed >= self._wait_timeout_sec:
                    self.get_logger().warn(
                        f'Map wait timeout ({self._wait_timeout_sec}s) reached. '
                        'Starting spin anyway.'
                    )
                    self._map_ready = True
                else:
                    self._publish_twist(0.0)
                    if elapsed - self._last_wait_log >= 2.0:
                        self.get_logger().info('Waiting for map before spinning...')
                        self._last_wait_log = elapsed
                    return
            else:
                self._publish_twist(0.0)
                elapsed = time.monotonic() - self._wait_start_monotonic
                if elapsed - self._last_wait_log >= 2.0:
                    self.get_logger().info('Waiting for map before spinning...')
                    self._last_wait_log = elapsed
                return

        now = self.get_clock().now()
        if self._start_time is None:
            self._start_time = now

        if self._phase == 'forward':
            if self._forward_start_time is None:
                self._forward_start_time = now
            duration_sec = abs(self._forward_distance / self._linear_speed)
            if (now - self._forward_start_time).nanoseconds >= int(duration_sec * 1e9):
                self._phase = 'forward_pause' if self._forward_pause_sec > 0.0 else 'spin'
                self._forward_start_time = None
                self._forward_pause_start_time = now if self._phase == 'forward_pause' else None
                self._publish_twist(0.0)
                return
            linear_x = math.copysign(abs(self._linear_speed), self._forward_distance)
            self._publish_linear(linear_x)
            return

        if self._phase == 'forward_pause':
            if (now - self._forward_pause_start_time).nanoseconds >= int(self._forward_pause_sec * 1e9):
                self._phase = 'spin'
                self._forward_pause_start_time = None
            else:
                self._publish_twist(0.0)
                return

        if (now - self._start_time).nanoseconds < int(self._start_delay_sec * 1e9):
            self._publish_twist(0.0)
            return

        if self._segment_index >= len(self._angles):
            self._finish()
            return

        if self._pause_start_time is not None:
            if (now - self._pause_start_time).nanoseconds >= int(self._pause_sec * 1e9):
                self._pause_start_time = None
                self._segment_start_time = now
            else:
                self._publish_twist(0.0)
                return

        if self._segment_start_time is None:
            self._segment_start_time = now

        angle = self._angles[self._segment_index]
        duration_sec = abs(angle / self._angular_speed)
        if (now - self._segment_start_time).nanoseconds >= int(duration_sec * 1e9):
            self._segment_index += 1
            self._segment_start_time = None
            if self._pause_sec > 0.0 and self._segment_index < len(self._angles):
                self._pause_start_time = now
            else:
                self._pause_start_time = None
            self._publish_twist(0.0)
            return

        angular_z = math.copysign(abs(self._angular_speed), angle)
        self._publish_twist(angular_z)


def main() -> None:
    rclpy.init()
    node = InitialSpin()
    rclpy.spin(node)


if __name__ == '__main__':
    main()
