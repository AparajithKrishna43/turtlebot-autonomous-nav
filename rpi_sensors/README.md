# rpi_sensors — Raspberry Pi 5 Sensor Drivers

ROS 2 package providing sensor driver nodes for:
- **Pi Camera v1 (5MP)** → publishes `sensor_msgs/Image` and `CompressedImage`
- **MPU6050 Accelerometer/Gyroscope** → publishes `sensor_msgs/Imu`

---

## Hardware Wiring

### MPU6050 → Raspberry Pi 5

| MPU6050 Pin | RPi 5 Pin | GPIO     |
|-------------|-----------|----------|
| VCC         | Pin 1     | 3.3V     |
| GND         | Pin 6     | GND      |
| SDA         | Pin 3     | GPIO2 (SDA1) |
| SCL         | Pin 5     | GPIO3 (SCL1) |

### Pi Camera v1 (5MP)
Connect the ribbon cable to the **CAM** connector on the RPi 5.

---

## Deployment (Docker on RPi 5)

### Prerequisites (one-time, on the Pi host OS)
```bash
# Enable I2C and Camera
sudo raspi-config
# → Interface Options → I2C → Enable
# → Interface Options → Camera → Enable
sudo reboot
```

### 1. Clone the repo on the Pi
```bash
cd ~
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO
```

### 2. Launch with Docker
```bash
# Option A: Interactive shell (recommended for first time)
bash docker_run.sh

# Then inside the container:
colcon build --packages-select rpi_sensors
source install/setup.bash
ros2 launch rpi_sensors sensors.launch.py

# Option B: Build + launch directly
bash docker_run.sh launch
```

The `docker_run.sh` script automatically:
- Uses the `ros:humble` image
- Passes through I2C and camera hardware
- Installs Python dependencies on first run
- Mounts your code into the container

### Re-entering the container
After the first run, the container is saved. Just run:
```bash
bash docker_run.sh
```

---

## Native Installation (without Docker)

```bash
# Install ROS 2 Humble + dependencies
sudo apt install -y ros-humble-ros-base python3-colcon-common-extensions
sudo apt install -y python3-smbus i2c-tools python3-picamera2 python3-opencv

# Build
mkdir -p ~/ros2_ws/src
cp -r rpi_sensors ~/ros2_ws/src/
cd ~/ros2_ws
colcon build --packages-select rpi_sensors
source install/setup.bash
ros2 launch rpi_sensors sensors.launch.py
```

---

## Verify

```bash
# Check topics are publishing
ros2 topic list

# Check publish rates
ros2 topic hz /camera/image_raw        # expect ~30 Hz
ros2 topic hz /imu/data                # expect ~100 Hz

# View raw data
ros2 topic echo /imu/data --once
ros2 topic echo /camera/image_compressed --once
```

---

## ROS Topics Published

| Topic                     | Message Type               | Rate     |
|---------------------------|----------------------------|----------|
| `/camera/image_raw`       | `sensor_msgs/Image`        | 30 Hz    |
| `/camera/image_compressed`| `sensor_msgs/CompressedImage`| 30 Hz  |
| `/imu/data`               | `sensor_msgs/Imu`          | 100 Hz   |

## ROS Parameters

### camera_node
| Parameter      | Default | Description                    |
|----------------|---------|--------------------------------|
| `width`        | 640     | Frame width in pixels          |
| `height`       | 480     | Frame height in pixels         |
| `fps`          | 30      | Capture framerate              |
| `jpeg_quality` | 80      | JPEG compression quality (1-100)|

### imu_node
| Parameter      | Default | Description                    |
|----------------|---------|--------------------------------|
| `i2c_bus`      | 1       | I2C bus number                 |
| `i2c_address`  | 0x68    | MPU6050 I2C address            |
| `publish_rate` | 100     | Publish frequency in Hz        |
| `accel_range`  | 2       | Accelerometer range (±2/4/8/16 g)|
| `gyro_range`   | 250     | Gyroscope range (±250/500/1000/2000 °/s)|
