# 🤖 TurtleBot ROS 2 Gazebo Simulation

A complete ROS 2 Humble simulation stack for a differential-drive TurtleBot with 2D LiDAR, SLAM Toolbox mapping, and Nav2 autonomous navigation — all running in Gazebo Classic 11 via WSL 2.

---

## 📋 Table of Contents

- [Features](#-features)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Launch Modes](#-launch-modes)
- [Package Structure](#-package-structure)
- [Robot Specifications](#-robot-specifications)
- [ROS 2 Topics & Services](#-ros-2-topics--services)
- [SLAM & Navigation Guide](#-slam--navigation-guide)
- [Configuration](#-configuration)
- [Troubleshooting](#-troubleshooting)
- [Architecture](#-architecture)

---

## ✨ Features

| Feature | Description |
|---|---|
| **Differential Drive Robot** | TurtleBot-style chassis with 2 drive wheels + caster |
| **2D LiDAR** | 360° laser scanner, 0.12–3.5m range, 10 Hz |
| **Custom Gazebo World** | 4×4m walled arena with 5 obstacles (cylinders + boxes) |
| **SLAM Toolbox** | Real-time 2D occupancy grid mapping with loop closure |
| **Nav2 Navigation** | Autonomous point-to-point navigation with obstacle avoidance |
| **Teleop Control** | Manual keyboard driving via `teleop_twist_keyboard` |
| **Pre-configured RViz2** | Two RViz profiles: basic and SLAM/Nav2 with all displays |
| **WSL 2 Optimized** | Timer-delayed launches and software rendering fallbacks |

---

## 🔧 Prerequisites

- **Windows 10/11** with WSL 2 enabled
- **Ubuntu 22.04 LTS** running inside WSL 2
- **ROS 2 Humble Hawksbill**
- **Gazebo Classic 11**

### First-Time Setup

If you haven't set up WSL + ROS 2 yet, run the provided setup scripts:

```powershell
# Step 1: Install WSL 2 (PowerShell as Admin, then reboot)
.\setup_wsl.ps1

# Step 2: Install ROS 2 + Gazebo (inside WSL Ubuntu terminal)
cd /mnt/d/Project/turtlebot_sim
bash setup_ros2.sh

# Step 3: Install SLAM + Nav2 packages
sudo apt install -y ros-humble-slam-toolbox ros-humble-navigation2 \
  ros-humble-nav2-bringup ros-humble-twist-mux
```

---

## 🚀 Quick Start

### Open WSL Ubuntu Terminal

```bash
wsl -d Ubuntu-22.04
cd /mnt/d/Project/turtlebot_sim
```

### Launch Basic Simulation (Gazebo + RViz)

```bash
bash run.sh
```

### Launch with SLAM + Autonomous Navigation

```bash
bash run.sh slam
```

### Drive the Robot (separate terminal)

```bash
wsl -d Ubuntu-22.04
cd /mnt/d/Project/turtlebot_sim
bash teleop.sh
```

### Rebuild After Changes

```bash
bash run.sh build          # Basic mode with rebuild
bash run.sh slam build     # SLAM mode with rebuild
```

---

## 🎮 Launch Modes

### Mode 1: Basic (`bash run.sh`)

Launches Gazebo + RViz2 + robot. Use teleop to drive manually.

```
┌─────────────────────────────────────────────────────┐
│  Gazebo (physics + visualization)                   │
│  robot_state_publisher (URDF → TF)                  │
│  RViz2 (RobotModel, TF, LaserScan, Odometry)       │
└─────────────────────────────────────────────────────┘
```

### Mode 2: SLAM + Nav2 (`bash run.sh slam`)

Full autonomous stack. Build a map by driving around, then send Nav2 goals.

```
┌─────────────────────────────────────────────────────┐
│  Gazebo (physics + sensors)                         │
│  robot_state_publisher (URDF → TF)                  │
│  SLAM Toolbox (async mapping → /map)                │
│  Nav2 (planner + controller + costmaps + behaviors) │
│  RViz2 (Map, Paths, Costmaps, Goal Pose tool)       │
└─────────────────────────────────────────────────────┘
```

---

## 📁 Package Structure

```
turtlebot_sim/
├── CMakeLists.txt                 # Build config (installs all dirs)
├── package.xml                    # Package manifest + dependencies
│
├── urdf/
│   └── turtlebot.urdf.xacro       # Robot model + Gazebo plugins
│
├── worlds/
│   └── obstacles.world            # Gazebo arena (4×4m with obstacles)
│
├── config/
│   ├── slam_params.yaml           # SLAM Toolbox configuration
│   └── nav2_params.yaml           # Nav2 full stack parameters
│
├── launch/
│   ├── bringup.launch.py          # Basic: Gazebo + RSP + RViz
│   └── slam_nav.launch.py         # Full: Gazebo + SLAM + Nav2 + RViz
│
├── rviz/
│   ├── config.rviz                # Basic RViz profile
│   └── slam_config.rviz           # SLAM/Nav2 RViz profile
│
├── meshes/                        # Reserved for custom meshes
│
├── run.sh                         # 🚀 Main launcher script
├── teleop.sh                      # 🎮 Teleop launcher script
├── setup_wsl.ps1                  # WSL 2 installer (PowerShell)
├── setup_ros2.sh                  # ROS 2 + Gazebo installer (bash)
├── build_and_run.sh               # Legacy build & launch script
└── README.md                      # This file
```

---

## 🤖 Robot Specifications

| Component | Specification |
|---|---|
| **Chassis** | Box 0.28 × 0.28 × 0.07 m, mass: 1.0 kg |
| **Drive Wheels** | 2× cylinder, r=0.033 m, w=0.026 m, mass: 0.1 kg each |
| **Caster Wheel** | Sphere r=0.015 m, frictionless (μ=0) |
| **LiDAR** | Cylinder r=0.04 m, h=0.02 m, mounted on top |
| **Drive Type** | Differential drive, wheel separation: 0.28 m |
| **Max Linear Vel** | 0.22 m/s |
| **Max Angular Vel** | 1.0 rad/s |
| **LiDAR Range** | 0.12 – 3.5 m, 360° FOV, 360 samples |
| **LiDAR Rate** | 10 Hz |

### TF Tree

```
odom
 └── base_footprint
      └── base_link
           ├── left_wheel     (continuous joint)
           ├── right_wheel    (continuous joint)
           ├── caster_wheel   (fixed joint)
           └── lidar_link     (fixed joint)
```

When SLAM is running, the tree extends: `map → odom → base_footprint → ...`

---

## 📡 ROS 2 Topics & Services

### Published Topics

| Topic | Type | Source | Description |
|---|---|---|---|
| `/scan` | `sensor_msgs/LaserScan` | Gazebo LiDAR plugin | 360° laser scan data |
| `/odom` | `nav_msgs/Odometry` | Gazebo diff-drive plugin | Robot odometry |
| `/cmd_vel` | `geometry_msgs/Twist` | teleop / Nav2 | Velocity commands |
| `/robot_description` | `std_msgs/String` | robot_state_publisher | URDF XML |
| `/tf`, `/tf_static` | `tf2_msgs/TFMessage` | RSP + diff-drive | Transform tree |
| `/map` | `nav_msgs/OccupancyGrid` | SLAM Toolbox | 2D occupancy grid map |
| `/plan` | `nav_msgs/Path` | Nav2 Planner | Global navigation path |
| `/local_plan` | `nav_msgs/Path` | Nav2 Controller | Local trajectory |
| `/global_costmap/costmap` | `nav_msgs/OccupancyGrid` | Nav2 | Global cost map |
| `/local_costmap/costmap` | `nav_msgs/OccupancyGrid` | Nav2 | Local cost map |

### Key Services

| Service | Description |
|---|---|
| `/spawn_entity` | Gazebo entity spawning |
| `/navigate_to_pose` | Nav2 goal action |
| `/slam_toolbox/save_map` | Save the current SLAM map |

---

## 🗺️ SLAM & Navigation Guide

### Step 1: Launch SLAM Mode

```bash
bash run.sh slam
```

Wait ~20 seconds for all nodes to initialize. You'll see the Gazebo world and RViz2 with an empty map.

### Step 2: Build the Map

Open a second terminal and drive the robot around:

```bash
bash teleop.sh
```

Drive slowly around the arena. You'll see the occupancy grid map building in real-time in RViz2. Cover all areas to get a complete map.

### Step 3: Send Navigation Goals

Once you have a reasonable map:

1. In RViz2, click the **"2D Goal Pose"** button in the toolbar
2. Click and drag on the map to set a goal position and orientation
3. Nav2 will compute a path (shown in cyan) and drive the robot autonomously
4. The local path (yellow) shows the current trajectory being followed

### Step 4: Save the Map (Optional)

```bash
ros2 service call /slam_toolbox/save_map slam_toolbox/srv/SaveMap \
  "{name: {data: '/home/krish/my_map'}}"
```

### Tips

- **Drive slowly** when mapping — fast driving produces poor maps
- **Make loops** — SLAM Toolbox uses loop closure to correct drift
- **Toggle costmaps** in RViz2 (check "Global Costmap" / "Local Costmap") to see what Nav2 sees
- **If navigation fails**, the robot will attempt recovery behaviors (spin, backup, wait)

---

## ⚙️ Configuration

### SLAM Toolbox (`config/slam_params.yaml`)

| Parameter | Value | Description |
|---|---|---|
| `mode` | `mapping` | Online async SLAM |
| `resolution` | `0.05` | Map grid resolution (5 cm) |
| `max_laser_range` | `3.5` | Matches LiDAR max range |
| `do_loop_closing` | `true` | Enables loop closure detection |
| `map_update_interval` | `5.0` | Map publish interval (seconds) |

### Nav2 (`config/nav2_params.yaml`)

| Parameter | Value | Description |
|---|---|---|
| `max_vel_x` | `0.22` | Max forward speed (m/s) |
| `max_vel_theta` | `1.0` | Max rotation speed (rad/s) |
| `robot_radius` | `0.18` | Footprint radius for costmap |
| `inflation_radius` | `0.35` | Obstacle inflation for safety |
| `xy_goal_tolerance` | `0.15` | Goal reached threshold (m) |
| `planner` | `NavfnPlanner` | A* / Dijkstra global planner |
| `controller` | `DWB` | Dynamic Window local planner |

---

## 🔧 Troubleshooting

| Problem | Solution |
|---|---|
| **Gazebo black screen** | Run `export LIBGL_ALWAYS_SOFTWARE=1` before launching |
| **Gazebo crash (exit 255)** | Restart WSL: `wsl --shutdown` then reopen terminal |
| **TF extrapolation errors** | Run `sudo hwclock -s` to sync WSL clock |
| **No GUI windows** | Test WSLg: `xcalc` should open a calculator window |
| **Spawn entity timeout** | Gazebo is slow to start in WSL — the launch file has a 10s delay built in |
| **Nav2 not responding** | Wait ~20s after launch for all Nav2 nodes to activate |
| **Robot doesn't move** | Check `ros2 topic echo /cmd_vel` — ensure teleop/Nav2 is publishing |
| **Map not updating** | Verify `/scan` is publishing: `ros2 topic hz /scan` |
| **SLAM drift** | Drive slower, make loops for loop closure |

### Useful Debug Commands

```bash
# Check all running nodes
ros2 node list

# Verify TF tree
ros2 run tf2_tools view_frames

# Check topic frequencies
ros2 topic hz /scan
ros2 topic hz /odom

# Monitor Nav2 status
ros2 topic echo /navigate_to_pose/_action/status

# Check if SLAM is publishing the map
ros2 topic echo /map --once | head -10
```

---

## 🏗️ Architecture

```
                    ┌──────────────────────────────────────┐
                    │           Gazebo Classic 11           │
                    │  ┌────────────────┐  ┌─────────────┐ │
  /cmd_vel ────────►│  │   Diff Drive   │  │  LiDAR Ray  │ │
                    │  │    Plugin       │  │  Sensor     │ │
                    │  └──────┬─────────┘  └─────┬───────┘ │
                    └─────────┼──────────────────┼─────────┘
                              │                  │
                         /odom, /tf           /scan
                              │                  │
                    ┌─────────▼──────────────────▼─────────┐
                    │           ROS 2 Humble                │
                    │                                       │
                    │  ┌────────────────────────────────┐   │
                    │  │   robot_state_publisher         │   │
                    │  │   (URDF → /tf_static)           │   │
                    │  └────────────────────────────────┘   │
                    │                                       │
                    │  ┌────────────────────────────────┐   │
                    │  │   SLAM Toolbox                  │   │
                    │  │   /scan + /tf → /map            │   │
                    │  └────────────────────────────────┘   │
                    │                                       │
                    │  ┌────────────────────────────────┐   │
                    │  │   Nav2 Stack                    │   │
                    │  │   Planner → Controller → /cmd_vel│  │
                    │  │   + Costmaps + Behaviors        │   │
                    │  └────────────────────────────────┘   │
                    │                                       │
                    │  ┌────────────────────────────────┐   │
                    │  │   RViz2                         │   │
                    │  │   Map + Paths + LaserScan + TF  │   │
                    │  └────────────────────────────────┘   │
                    └───────────────────────────────────────┘
```

---

## 📜 License

MIT
