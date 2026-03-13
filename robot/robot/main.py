"""
Autonomous Mobile Navigation Robot
Hardware: Raspberry Pi 5, MPU6050, Pi Camera Module v1, L298N Motor Driver
Features: Point-to-point navigation, Obstacle detection, Object recognition
"""

import time
import threading
import logging
from motor_controller import MotorController
from mpu6050_sensor import MPU6050
from camera_module import CameraModule
from navigation import Navigator

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


class AutonomousRobot:
    def __init__(self):
        logger.info("Initializing Autonomous Robot...")

        # Initialize subsystems
        self.motors = MotorController()
        self.imu = MPU6050()
        self.camera = CameraModule()
        self.navigator = Navigator(self.motors, self.imu, self.camera)

        self.running = False
        self._obstacle_thread = None

        logger.info("Robot initialized successfully.")

    def go_to(self, distance_cm: float, bearing_deg: float = 0.0):
        """
        Navigate to a point defined by distance (cm) and bearing (degrees).
        bearing_deg: 0=forward, 90=right, -90=left, 180=backward
        """
        logger.info(f"Navigation target: {distance_cm:.1f} cm at {bearing_deg:.1f}°")
        self.running = True
        self._start_obstacle_monitor()

        try:
            self.navigator.navigate_to(distance_cm, bearing_deg)
        finally:
            self.running = False
            self._stop_obstacle_monitor()
            self.motors.stop()
            logger.info("Navigation complete.")

    def run_waypoints(self, waypoints: list):
        """
        Navigate through a list of waypoints.
        Each waypoint: (distance_cm, bearing_deg)
        Example: [(100, 0), (50, 90), (100, 0)]
        """
        logger.info(f"Starting waypoint mission: {len(waypoints)} waypoints")
        for i, (dist, bearing) in enumerate(waypoints):
            logger.info(f"Waypoint {i+1}/{len(waypoints)}: {dist}cm @ {bearing}°")
            self.go_to(dist, bearing)
            time.sleep(0.5)  # Brief pause between waypoints
        logger.info("Waypoint mission complete.")

    def _start_obstacle_monitor(self):
        self._obstacle_thread = threading.Thread(
            target=self._obstacle_loop, daemon=True
        )
        self._obstacle_thread.start()

    def _stop_obstacle_monitor(self):
        self.running = False

    def _obstacle_loop(self):
        """Continuously monitor for obstacles while navigating."""
        while self.running:
            result = self.camera.detect_obstacle()
            if result['obstacle_detected']:
                logger.warning(f"Obstacle detected! Distance estimate: {result.get('estimated_distance', 'N/A')}")
                self.navigator.handle_obstacle(result)
            time.sleep(0.1)

    def identify_objects(self):
        """Run object recognition and return detected objects."""
        logger.info("Running object recognition...")
        objects = self.camera.recognize_objects()
        for obj in objects:
            logger.info(f"Detected: {obj['label']} (confidence: {obj['confidence']:.2f})")
        return objects

    def shutdown(self):
        """Safely shut down all systems."""
        logger.info("Shutting down robot...")
        self.running = False
        self.motors.stop()
        self.camera.release()
        logger.info("Shutdown complete.")


# ──────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────
if __name__ == "__main__":
    robot = AutonomousRobot()

    try:
        # Example: scan for objects first
        robot.identify_objects()

        # Example waypoint mission
        # (distance_cm, bearing_degrees)
        mission = [
            (100,   0),   # Move forward 100 cm
            (  0,  90),   # Turn right 90°
            ( 80,   0),   # Move forward 80 cm
            (  0, -90),   # Turn left 90°
            (100,   0),   # Move forward 100 cm
        ]
        robot.run_waypoints(mission)

    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    finally:
        robot.shutdown()
