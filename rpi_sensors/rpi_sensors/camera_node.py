#!/usr/bin/env python3
"""
Pi Camera v1 (5MP) ROS 2 Node for Raspberry Pi 5
-------------------------------------------------
Captures frames using picamera2 (libcamera) and publishes them as:
  - sensor_msgs/Image         on /camera/image_raw
  - sensor_msgs/CompressedImage on /camera/image_compressed

Parameters:
  - width       (int, default 640)    — frame width in pixels
  - height      (int, default 480)    — frame height in pixels
  - fps         (int, default 30)     — capture framerate
  - jpeg_quality (int, default 80)    — JPEG compression quality (1-100)

Install dependency:
  sudo apt install -y python3-picamera2
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CompressedImage
from builtin_interfaces.msg import Time
import numpy as np
import time


class CameraNode(Node):
    def __init__(self):
        super().__init__('camera_node')

        # ── Declare parameters ─────────────────────────────────────
        self.declare_parameter('width', 640)
        self.declare_parameter('height', 480)
        self.declare_parameter('fps', 30)
        self.declare_parameter('jpeg_quality', 80)

        self.width = self.get_parameter('width').value
        self.height = self.get_parameter('height').value
        self.fps = self.get_parameter('fps').value
        self.jpeg_quality = self.get_parameter('jpeg_quality').value

        # ── Publishers ─────────────────────────────────────────────
        self.image_pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.compressed_pub = self.create_publisher(
            CompressedImage, '/camera/image_compressed', 10
        )

        # ── Initialize camera ─────────────────────────────────────
        try:
            from picamera2 import Picamera2
            self.picam = Picamera2()

            config = self.picam.create_preview_configuration(
                main={'size': (self.width, self.height), 'format': 'RGB888'}
            )
            self.picam.configure(config)
            self.picam.start()
            time.sleep(1.0)  # let auto-exposure settle

            self.get_logger().info(
                f'📷 Pi Camera started: {self.width}x{self.height} @ {self.fps} FPS'
            )
            self.camera_ok = True

        except Exception as e:
            self.get_logger().error(f'❌ Failed to initialize Pi Camera: {e}')
            self.get_logger().error(
                'Make sure the camera is connected and enabled via raspi-config.'
            )
            self.camera_ok = False

        # ── Capture timer ──────────────────────────────────────────
        period = 1.0 / self.fps
        self.create_timer(period, self.capture_and_publish)
        self.frame_count = 0

    def capture_and_publish(self):
        """Capture a frame and publish as Image + CompressedImage."""
        if not self.camera_ok:
            return

        try:
            # Capture RGB frame as numpy array
            frame = self.picam.capture_array()

            now = self.get_clock().now().to_msg()
            self.frame_count += 1

            # ── Publish raw Image ──────────────────────────────────
            img_msg = Image()
            img_msg.header.stamp = now
            img_msg.header.frame_id = 'camera_link'
            img_msg.height = frame.shape[0]
            img_msg.width = frame.shape[1]
            img_msg.encoding = 'rgb8'
            img_msg.is_bigendian = False
            img_msg.step = frame.shape[1] * 3  # 3 bytes per pixel (RGB)
            img_msg.data = frame.tobytes()

            self.image_pub.publish(img_msg)

            # ── Publish compressed Image (JPEG) ────────────────────
            import cv2
            encode_param = [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
            # Convert RGB → BGR for cv2
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            success, encoded = cv2.imencode('.jpg', bgr_frame, encode_param)

            if success:
                comp_msg = CompressedImage()
                comp_msg.header.stamp = now
                comp_msg.header.frame_id = 'camera_link'
                comp_msg.format = 'jpeg'
                comp_msg.data = encoded.tobytes()
                self.compressed_pub.publish(comp_msg)

            # Log every 5 seconds
            if self.frame_count % (self.fps * 5) == 0:
                self.get_logger().info(
                    f'📷 Published {self.frame_count} frames '
                    f'({self.width}x{self.height})'
                )

        except Exception as e:
            self.get_logger().error(f'Camera capture error: {e}')

    def destroy_node(self):
        """Clean up camera resources."""
        if self.camera_ok:
            try:
                self.picam.stop()
                self.get_logger().info('📷 Camera stopped.')
            except Exception:
                pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = CameraNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
