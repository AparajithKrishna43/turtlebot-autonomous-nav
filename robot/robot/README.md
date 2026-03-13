# Autonomous Mobile Navigation Robot
## Hardware
| Component | Details |
|-----------|---------|
| SBC | Raspberry Pi 5 |
| IMU | MPU6050 (I2C, address 0x68) |
| Camera | Pi Camera Module v1 |
| Motor Driver | L298N |

---

## Wiring Guide

### L298N → Raspberry Pi 5 (BCM)
```
L298N     →  RPi GPIO
ENA       →  GPIO 12  (PWM)
IN1       →  GPIO 20
IN2       →  GPIO 21
ENB       →  GPIO 13  (PWM)
IN3       →  GPIO 24
IN4       →  GPIO 25
GND       →  GND
```

### MPU6050 → Raspberry Pi 5
```
MPU6050   →  RPi
VCC       →  3.3V (Pin 1)
GND       →  GND  (Pin 6)
SDA       →  GPIO 2 (Pin 3)
SCL       →  GPIO 3 (Pin 5)
```

### Pi Camera
Connect to the CSI camera port. Enable with `raspi-config`.

---

## Software Setup

### 1. Enable I2C & Camera
```bash
sudo raspi-config
# Interface Options → I2C → Enable
# Interface Options → Camera → Enable
sudo reboot
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Download MobileNet SSD model (for object recognition)
```bash
mkdir models && cd models
wget https://raw.githubusercontent.com/chuanqi305/MobileNet-SSD/master/deploy.prototxt \
     -O MobileNetSSD_deploy.prototxt
wget https://drive.google.com/uc?id=0B3gersZ2cHIxRm5PMWRoTkdHdHc \
     -O MobileNetSSD_deploy.caffemodel
cd ..
```

### 4. Calibrate robot constants
Open `navigation.py` and adjust:
- `ROBOT_SPEED_CM_PER_SEC` — measure how far robot travels in 1 sec at default speed
- `TURN_DEG_PER_SEC` — measure how many degrees it turns in 1 sec

### 5. Calibrate IMU (do once on flat surface)
```python
from mpu6050_sensor import MPU6050
imu = MPU6050()
imu.calibrate()
```

### 6. Run
```bash
python main.py
```

---

## Project Structure
```
robot/
├── main.py              # Entry point & mission planner
├── motor_controller.py  # L298N GPIO control
├── mpu6050_sensor.py    # IMU: accelerometer + gyro
├── camera_module.py     # Obstacle detection + object recognition
├── navigation.py        # Point-to-point navigation logic
├── models/              # MobileNet SSD model files (download separately)
│   ├── MobileNetSSD_deploy.prototxt
│   └── MobileNetSSD_deploy.caffemodel
├── requirements.txt
└── README.md
```

---

## Tuning Tips
- **Straight driving**: Adjust `HEADING_KP` in `navigation.py` if robot drifts
- **Turning accuracy**: Increase/decrease `HEADING_TOLERANCE_DEG`
- **Obstacle sensitivity**: Tune `OBSTACLE_AREA_THRESHOLD` in `camera_module.py`
- **Object detection confidence**: Adjust `CONFIDENCE_THRESHOLD`
