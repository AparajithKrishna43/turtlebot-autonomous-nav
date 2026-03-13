# Autonomous Navigation Robot

Differential-drive robot with LIDAR-based obstacle avoidance, SLAM mapping, and autonomous exploration. Includes a Gazebo simulation stack (runs on PC via WSL) and hardware sensor drivers (runs on Raspberry Pi 5).

## Repository Structure

```
.
├── turtlebot_sim/         Gazebo simulation package (ROS 2, WSL)
│   ├── urdf/              Robot description (XACRO)
│   ├── worlds/            Gazebo world file (4x4m walled arena with obstacles)
│   ├── launch/            Launch files (bringup, SLAM+Nav2, autonomous)
│   ├── config/            Nav2 and SLAM Toolbox parameter files
│   ├── rviz/              RViz2 display configurations
│   ├── auto_drive.py      Reactive LIDAR obstacle avoidance node
│   └── run.sh             Unified launcher script
│
├── rpi_sensors/           Hardware sensor drivers (ROS 2, RPi 5)
│   ├── rpi_sensors/
│   │   ├── camera_node.py Pi Camera v1 (5MP) image publisher
│   │   └── imu_node.py    MPU6050 accelerometer/gyroscope driver
│   └── launch/            Sensor launch file
│
├── robot/                 Standalone robot control (non-ROS, RPi 5)
│   └── robot/
│       ├── main.py            Waypoint mission runner
│       ├── motor_controller.py L298N motor driver interface
│       ├── mpu6050_sensor.py   IMU readings and heading estimation
│       ├── camera_module.py    Obstacle detection and object recognition
│       └── navigation.py      Point-to-point navigation controller
│
├── docker_run.sh          Docker launcher for RPi 5 deployment
├── RPi_Commands.txt       Quick reference for all RPi terminal commands
└── .gitignore
```

## Robot Specifications

### Simulated Robot (turtlebot_sim)

| Property          | Value                            |
|-------------------|----------------------------------|
| Drive type        | Differential drive (2 wheels + caster) |
| Chassis           | 280 x 280 x 70 mm, 1.0 kg       |
| Wheel diameter    | 66 mm                            |
| Wheel separation  | 280 mm                           |
| Sensor            | 360-degree LIDAR (3.5m range, 10Hz) |
| Max linear speed  | 0.22 m/s                         |
| Max angular speed | 1.0 rad/s                        |
| Simulation world  | 4x4m walled arena with 5 obstacles (3 cylinders, 2 boxes) |

### Physical Hardware (RPi 5)

| Component         | Details                          |
|-------------------|----------------------------------|
| Compute           | Raspberry Pi 5, 8GB RAM          |
| IMU               | MPU6050 (accelerometer + gyroscope, I2C) |
| Camera            | Pi Camera v1, 5MP                |
| Motor driver      | L298N                            |

---

## 1. Simulation (Windows + WSL)

The simulation stack runs in WSL with ROS 2 Humble and Gazebo Classic 11.

### Prerequisites

- Windows 10/11 with WSL2 enabled
- Ubuntu 22.04 in WSL
- ROS 2 Humble, Gazebo Classic 11, SLAM Toolbox, Nav2

### Launch Modes

```bash
cd /mnt/d/Project/turtlebot_sim

# Basic: Gazebo + RViz (manual teleop)
bash run.sh build

# SLAM: Gazebo + SLAM Toolbox + Nav2 + RViz (goal-based navigation)
bash run.sh slam build

# Autonomous: Gazebo + SLAM + RViz + auto_drive (no teleop needed)
bash run.sh auto build
```

The `build` flag rebuilds the package before launching. Omit it on subsequent runs.

### Autonomous Navigation (auto_drive.py)

The auto_drive node implements a reactive state machine:

| State       | Trigger                        | Behavior                              |
|-------------|--------------------------------|---------------------------------------|
| FORWARD     | Front clear (> 0.5m)          | Drive at 0.22 m/s, gentle side correction |
| TURN LEFT   | Obstacle ahead, more room left | Rotate at 0.8 rad/s, creep at 0.02 m/s |
| TURN RIGHT  | Obstacle ahead, more room right| Rotate at -0.8 rad/s, creep at 0.02 m/s |
| BACKUP      | Front < 0.25m or stuck > 2s   | Reverse at -0.15 m/s for 1.2-1.5s    |
| SPIN        | After backup completes        | Rotate in place at 1.0 rad/s for 1.5-2s |

LIDAR scan is split into 5 regions: front (40 deg), front-left (40 deg), front-right (40 deg), left (60 deg), right (60 deg). Stuck detection triggers if the robot moves less than 1mm over 20 consecutive control ticks (2 seconds).

### SLAM and Nav2 Configuration

- SLAM Toolbox: Online async mode, 5.5m max range, 0.05m resolution, loop closure enabled
- Nav2 planner: NavFn (Dijkstra), DWB local controller
- Costmaps: 3x3m local (rolling), global with static + obstacle + inflation layers
- Robot radius: 0.18m, inflation radius: 0.35m

---

## 2. Hardware Sensor Drivers (rpi_sensors)

ROS 2 Python package for the Raspberry Pi 5. Publishes sensor data over standard ROS 2 topics.

### ROS Topics

| Topic                      | Type                        | Rate    | Source      |
|----------------------------|-----------------------------|---------|-------------|
| `/camera/image_raw`        | `sensor_msgs/Image`         | 30 Hz   | Pi Camera   |
| `/camera/image_compressed` | `sensor_msgs/CompressedImage` | 30 Hz | Pi Camera   |
| `/imu/data`                | `sensor_msgs/Imu`           | 100 Hz  | MPU6050     |

### Node Parameters

**camera_node:**

| Parameter      | Default | Range       |
|----------------|---------|-------------|
| `width`        | 640     | pixels      |
| `height`       | 480     | pixels      |
| `fps`          | 30      | 1-60        |
| `jpeg_quality` | 80      | 1-100       |

**imu_node:**

| Parameter      | Default | Options             |
|----------------|---------|---------------------|
| `i2c_bus`      | 1       | I2C bus number      |
| `i2c_address`  | 0x68    | 0x68 or 0x69        |
| `publish_rate` | 100     | Hz                  |
| `accel_range`  | 2       | 2, 4, 8, 16 (g)    |
| `gyro_range`   | 250     | 250, 500, 1000, 2000 (deg/s) |

### MPU6050 Wiring

| MPU6050 | RPi 5 Pin | Function   |
|---------|-----------|------------|
| VCC     | Pin 1     | 3.3V       |
| GND     | Pin 6     | Ground     |
| SDA     | Pin 3     | GPIO2/SDA1 |
| SCL     | Pin 5     | GPIO3/SCL1 |

---

## 3. RPi 5 Deployment (Docker)

The sensor drivers run inside a `ros:humble` Docker container on the Raspberry Pi 5.

### One-Time Setup

```bash
# Enable I2C on the Pi host
sudo raspi-config   # Interface Options > I2C > Enable

# Clone the repository
cd ~
git clone https://github.com/AparajithKrishna43/turtlebot-autonomous-nav.git
```

### Run

```bash
cd ~/turtlebot-autonomous-nav

# Interactive mode (first time, installs dependencies automatically)
bash docker_run.sh

# Inside the container:
colcon build --packages-select rpi_sensors
source install/setup.bash
ros2 launch rpi_sensors sensors.launch.py
```

### Restart After Reboot

```bash
cd ~/turtlebot-autonomous-nav
docker start -ai rpi_sensors_container
```

### Docker Flags Used

The `docker_run.sh` script runs the container with:
- `--privileged` for hardware access
- `--device /dev/i2c-1` for MPU6050
- `--device /dev/video0` for Pi Camera
- `--network host` for ROS 2 topic visibility
- Volume mount for live code editing

### Verify

```bash
# In a second terminal:
docker exec -it rpi_sensors_container bash
source /opt/ros/humble/setup.bash
source /ros2_ws/install/setup.bash

ros2 node list            # /camera_node, /imu_node
ros2 topic list           # /imu/data, /camera/image_raw, etc.
ros2 topic hz /imu/data   # ~100 Hz with sensor connected
```

---

## 4. Standalone Robot Control (robot/)

Non-ROS Python modules for direct hardware control. Uses L298N motor driver, MPU6050 for heading, and Pi Camera for obstacle detection via OpenCV.

### Usage

```bash
cd robot/robot
pip3 install -r requirements.txt
python3 main.py
```

### Waypoint Navigation

```python
robot = AutonomousRobot()
mission = [
    (100,   0),   # Forward 100 cm
    (  0,  90),   # Turn right 90 deg
    ( 80,   0),   # Forward 80 cm
]
robot.run_waypoints(mission)
```

---

## Updating Code

After making changes on the development machine:

```bash
# On PC (Windows):
git add .
git commit -m "description of changes"
git push

# On RPi 5:
cd ~/turtlebot-autonomous-nav
git pull
docker start -ai rpi_sensors_container
colcon build --packages-select rpi_sensors
source install/setup.bash
ros2 launch rpi_sensors sensors.launch.py
```

---

## Dependencies

### Simulation (WSL)
- ROS 2 Humble
- Gazebo Classic 11
- SLAM Toolbox
- Nav2
- xacro, robot_state_publisher, joint_state_publisher

### RPi 5 (Docker)
- ros:humble Docker image
- smbus2 (MPU6050 I2C driver)
- picamera2 (Pi Camera interface)
- OpenCV (image compression)
- i2c-tools (hardware verification)
