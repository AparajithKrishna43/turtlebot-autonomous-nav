"""
Launch file for Raspberry Pi 5 sensor nodes.
Starts both the Pi Camera and MPU6050 IMU nodes.

Usage:
  ros2 launch rpi_sensors sensors.launch.py
  ros2 launch rpi_sensors sensors.launch.py camera_fps:=15 imu_rate:=50
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():

    # ── Launch arguments ───────────────────────────────────────────
    declare_camera_fps = DeclareLaunchArgument(
        'camera_fps', default_value='30',
        description='Camera capture framerate'
    )
    declare_camera_width = DeclareLaunchArgument(
        'camera_width', default_value='640',
        description='Camera frame width in pixels'
    )
    declare_camera_height = DeclareLaunchArgument(
        'camera_height', default_value='480',
        description='Camera frame height in pixels'
    )
    declare_imu_rate = DeclareLaunchArgument(
        'imu_rate', default_value='100',
        description='IMU publish rate in Hz'
    )

    # ── Nodes ──────────────────────────────────────────────────────

    camera_node = Node(
        package='rpi_sensors',
        executable='camera_node',
        name='camera_node',
        output='screen',
        parameters=[{
            'width': LaunchConfiguration('camera_width'),
            'height': LaunchConfiguration('camera_height'),
            'fps': LaunchConfiguration('camera_fps'),
            'jpeg_quality': 80,
        }],
    )

    imu_node = Node(
        package='rpi_sensors',
        executable='imu_node',
        name='imu_node',
        output='screen',
        parameters=[{
            'i2c_bus': 1,
            'i2c_address': 0x68,
            'publish_rate': LaunchConfiguration('imu_rate'),
            'accel_range': 2,
            'gyro_range': 250,
        }],
    )

    # ── Launch Description ─────────────────────────────────────────
    return LaunchDescription([
        declare_camera_fps,
        declare_camera_width,
        declare_camera_height,
        declare_imu_rate,
        camera_node,
        imu_node,
    ])
