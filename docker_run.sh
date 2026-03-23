#!/bin/bash
# ============================================================================
# Docker Run Script for RPi 5 Sensor Nodes
# ============================================================================
# Launches the ros:humble container with hardware access for:
#   - MPU6050 (I2C)
#   - Pi Camera
#
# Usage:
#   bash docker_run.sh          # Start container with interactive shell
#   bash docker_run.sh build    # Build the package inside the container
#   bash docker_run.sh launch   # Build + launch sensor nodes
# ============================================================================

set -e

CONTAINER_NAME="rpi_sensors_container"
IMAGE="ros:humble"
WORKSPACE="/ros2_ws"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# ── Check if container already exists ──────────────────────────────────────
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "📦 Container '${CONTAINER_NAME}' exists. Starting and attaching..."
    docker start -ai ${CONTAINER_NAME}
    exit 0
fi

# ── Determine which devices are available ──────────────────────────────────
DEVICE_FLAGS=""

if [ -e /dev/i2c-1 ]; then
    DEVICE_FLAGS+=" --device /dev/i2c-1"
    echo "✅ I2C device found: /dev/i2c-1"
else
    echo "⚠️  I2C device not found. Enable with: sudo raspi-config → I2C → Enable"
fi

if [ -e /dev/video0 ]; then
    DEVICE_FLAGS+=" --device /dev/video0"
    echo "✅ Camera device found: /dev/video0"
else
    echo "⚠️  Camera device not found. Enable with: sudo raspi-config → Camera → Enable"
fi

echo ""
echo "============================================"
echo "  🚀 Starting ROS 2 Humble Container"
echo "============================================"
echo "  Image:     ${IMAGE}"
echo "  Workspace: ${WORKSPACE}"
echo "  Mounting:  ${SCRIPT_DIR}/rpi_sensors → ${WORKSPACE}/src/rpi_sensors"
echo "============================================"
echo ""

# ── Run the container ──────────────────────────────────────────────────────
docker run -it \
    --name ${CONTAINER_NAME} \
    --privileged \
    ${DEVICE_FLAGS} \
    --network host \
    -v /run/udev:/run/udev:ro \
    -v "${SCRIPT_DIR}/rpi_sensors:${WORKSPACE}/src/rpi_sensors" \
    -w ${WORKSPACE} \
    ${IMAGE} \
    bash -c "
        echo '📦 Inside ROS 2 container.'
        echo ''

        # Source ROS 2
        source /opt/ros/humble/setup.bash

        # Check if dependencies are installed
        if ! python3 -c 'import smbus2' 2>/dev/null; then
            echo '📥 First run — installing dependencies...'
            apt-get update -qq
            apt-get install -y -qq python3-pip python3-opencv i2c-tools libcap-dev > /dev/null 2>&1
            pip3 install -q smbus2 picamera2
            echo '✅ Dependencies installed.'
            echo ''
        fi

        # Handle command arguments
        case '${1}' in
            build)
                echo '🔨 Building rpi_sensors...'
                colcon build --packages-select rpi_sensors
                source install/setup.bash
                echo '✅ Build complete.'
                ;;
            launch)
                echo '🔨 Building rpi_sensors...'
                colcon build --packages-select rpi_sensors
                source install/setup.bash
                echo '✅ Build complete. Launching sensor nodes...'
                echo ''
                ros2 launch rpi_sensors sensors.launch.py
                ;;
            *)
                echo 'Run these commands to get started:'
                echo '  colcon build --packages-select rpi_sensors'
                echo '  source install/setup.bash'
                echo '  ros2 launch rpi_sensors sensors.launch.py'
                echo ''
                exec bash
                ;;
        esac
    "
