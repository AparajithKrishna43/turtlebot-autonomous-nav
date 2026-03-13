"""
Camera Module — Pi Camera v1
Capabilities:
  1. Obstacle detection via optical flow / contour analysis (OpenCV)
  2. Object recognition via MobileNet SSD (lightweight, runs on Pi 5)
"""

import cv2
import numpy as np
import time
import logging
import os

logger = logging.getLogger(__name__)

# ── MobileNet SSD config ────────────────────────────
MODEL_DIR    = os.path.join(os.path.dirname(__file__), "models")
PROTO_FILE   = os.path.join(MODEL_DIR, "MobileNetSSD_deploy.prototxt")
WEIGHTS_FILE = os.path.join(MODEL_DIR, "MobileNetSSD_deploy.caffemodel")

COCO_CLASSES = [
    "background", "aeroplane", "bicycle", "bird", "boat",
    "bottle", "bus", "car", "cat", "chair", "cow",
    "diningtable", "dog", "horse", "motorbike", "person",
    "pottedplant", "sheep", "sofa", "train", "tvmonitor"
]

# Obstacle detection thresholds
OBSTACLE_AREA_THRESHOLD = 8000   # px² — contour area to flag as obstacle
OBSTACLE_CLOSE_RATIO    = 0.25   # fraction of frame width
CONFIDENCE_THRESHOLD    = 0.45


class CameraModule:
    def __init__(self, camera_index: int = 0, width: int = 320, height: int = 240):
        self.cap = cv2.VideoCapture(camera_index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.width  = width
        self.height = height

        # Background subtractor for obstacle detection
        self._bg_sub = cv2.createBackgroundSubtractorMOG2(
            history=100, varThreshold=40, detectShadows=False
        )

        # Load object recognition model (if available)
        self._net = None
        self._load_model()

        # Previous frame for optical flow
        self._prev_gray = None

        logger.info("CameraModule initialized.")

    def _load_model(self):
        if os.path.exists(PROTO_FILE) and os.path.exists(WEIGHTS_FILE):
            try:
                self._net = cv2.dnn.readNetFromCaffe(PROTO_FILE, WEIGHTS_FILE)
                logger.info("MobileNet SSD model loaded.")
            except Exception as e:
                logger.warning(f"Failed to load model: {e}")
        else:
            logger.warning(
                f"Model files not found in {MODEL_DIR}. "
                "Object recognition disabled. See README for download instructions."
            )

    def _read_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Failed to read frame from camera.")
        return frame

    # ── Obstacle Detection ──────────────────────────
    def detect_obstacle(self, debug: bool = False) -> dict:
        """
        Detect obstacles using motion-based contour analysis.
        Returns:
            {
                'obstacle_detected': bool,
                'direction': 'left' | 'center' | 'right' | None,
                'estimated_distance': 'close' | 'medium' | 'far' | None,
                'frame': annotated frame (if debug=True)
            }
        """
        frame = self._read_frame()
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur  = cv2.GaussianBlur(gray, (5, 5), 0)

        # Background subtraction mask
        mask = self._bg_sub.apply(blur)
        _, thresh = cv2.threshold(mask, 128, 255, cv2.THRESH_BINARY)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        obstacle_detected = False
        direction = None
        distance_est = None
        largest_area = 0

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > OBSTACLE_AREA_THRESHOLD:
                obstacle_detected = True
                if area > largest_area:
                    largest_area = area
                    x, y, w, h = cv2.boundingRect(cnt)
                    cx = x + w // 2

                    # Direction
                    if cx < self.width * 0.33:
                        direction = 'left'
                    elif cx > self.width * 0.66:
                        direction = 'right'
                    else:
                        direction = 'center'

                    # Rough distance estimation from bounding box width
                    ratio = w / self.width
                    if ratio > OBSTACLE_CLOSE_RATIO:
                        distance_est = 'close'
                    elif ratio > 0.10:
                        distance_est = 'medium'
                    else:
                        distance_est = 'far'

                    if debug:
                        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 2)

        result = {
            'obstacle_detected': obstacle_detected,
            'direction': direction,
            'estimated_distance': distance_est,
        }
        if debug:
            result['frame'] = frame

        return result

    # ── Object Recognition ──────────────────────────
    def recognize_objects(self, debug: bool = False) -> list:
        """
        Detect and classify objects using MobileNet SSD.
        Returns list of:
            {'label': str, 'confidence': float, 'bbox': (x,y,w,h)}
        Falls back to colour-blob detection if model not loaded.
        """
        frame = self._read_frame()

        if self._net is None:
            logger.warning("No model loaded — using colour blob fallback.")
            return self._blob_fallback(frame)

        blob = cv2.dnn.blobFromImage(
            cv2.resize(frame, (300, 300)),
            0.007843, (300, 300), 127.5
        )
        self._net.setInput(blob)
        detections = self._net.forward()

        results = []
        h, w = frame.shape[:2]

        for i in range(detections.shape[2]):
            confidence = float(detections[0, 0, i, 2])
            if confidence < CONFIDENCE_THRESHOLD:
                continue

            class_id = int(detections[0, 0, i, 1])
            label = COCO_CLASSES[class_id] if class_id < len(COCO_CLASSES) else "unknown"

            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            x1, y1, x2, y2 = box.astype(int)

            results.append({
                'label': label,
                'confidence': confidence,
                'bbox': (x1, y1, x2 - x1, y2 - y1)
            })

            if debug:
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"{label}: {confidence:.2f}",
                            (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (0, 255, 0), 1)

        return results

    def _blob_fallback(self, frame) -> list:
        """Colour-blob detector as fallback when no DNN model is available."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # Detect red objects (simple example)
        lower_red = np.array([0, 120, 70])
        upper_red = np.array([10, 255, 255])
        mask = cv2.inRange(hsv, lower_red, upper_red)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        results = []
        for cnt in contours:
            if cv2.contourArea(cnt) > 1000:
                x, y, w, h = cv2.boundingRect(cnt)
                results.append({'label': 'red_object', 'confidence': 1.0, 'bbox': (x, y, w, h)})
        return results

    # ── Utilities ────────────────────────────────────
    def capture_image(self, path: str = "/tmp/capture.jpg"):
        """Save a single frame to disk."""
        frame = self._read_frame()
        cv2.imwrite(path, frame)
        logger.info(f"Image saved to {path}")
        return path

    def release(self):
        self.cap.release()
        cv2.destroyAllWindows()
        logger.info("Camera released.")
