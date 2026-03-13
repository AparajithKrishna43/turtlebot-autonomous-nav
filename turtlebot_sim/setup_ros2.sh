#!/bin/bash
# ============================================================================
# ROS 2 Humble + Gazebo Setup Script for WSL 2 (Ubuntu 22.04)
# ============================================================================
# This script installs ROS 2 Humble, Gazebo Classic 11, and all dependencies
# needed for the turtlebot_sim package.
#
# Usage: bash setup_ros2.sh
# ============================================================================

set -e

echo "============================================"
echo "  TurtleBot Sim — ROS 2 Humble Setup"
echo "============================================"
echo ""

# ── 1. Locale setup ────────────────────────────────────────────────────────
echo "[1/7] Setting up locale..."
sudo apt update && sudo apt install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

# ── 2. Add ROS 2 apt repository ───────────────────────────────────────────
echo "[2/7] Adding ROS 2 repository..."
sudo apt install -y software-properties-common curl
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | \
  sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# ── 3. Install ROS 2 Humble ───────────────────────────────────────────────
echo "[3/7] Installing ROS 2 Humble Desktop (this takes a while)..."
sudo apt update
sudo apt install -y ros-humble-desktop

# ── 4. Install Gazebo + ROS 2 Gazebo packages ─────────────────────────────
echo "[4/7] Installing Gazebo Classic 11 and ROS 2 Gazebo packages..."
sudo apt install -y \
  ros-humble-gazebo-ros-pkgs \
  ros-humble-gazebo-ros \
  ros-humble-gazebo-plugins \
  gazebo

# ── 5. Install additional ROS 2 packages ──────────────────────────────────
echo "[5/7] Installing additional ROS 2 dependencies..."
sudo apt install -y \
  ros-humble-xacro \
  ros-humble-robot-state-publisher \
  ros-humble-joint-state-publisher \
  ros-humble-teleop-twist-keyboard \
  ros-humble-rviz2 \
  ros-humble-tf2-tools

# ── 6. Install colcon build tools ─────────────────────────────────────────
echo "[6/7] Installing colcon and build essentials..."
sudo apt install -y \
  python3-colcon-common-extensions \
  python3-rosdep \
  build-essential \
  cmake

# Initialize rosdep if not already done
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
  sudo rosdep init || true
fi
rosdep update || true

# ── 7. Shell setup ────────────────────────────────────────────────────────
echo "[7/7] Configuring shell environment..."

# Add ROS 2 sourcing to .bashrc if not already present
if ! grep -q "source /opt/ros/humble/setup.bash" ~/.bashrc; then
  echo "" >> ~/.bashrc
  echo "# ROS 2 Humble" >> ~/.bashrc
  echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
  echo 'export ROS_DOMAIN_ID=0' >> ~/.bashrc
fi

# Source it now
source /opt/ros/humble/setup.bash

echo ""
echo "============================================"
echo "  ✅ ROS 2 Humble installation complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo "  1. Close and reopen your terminal (or run: source ~/.bashrc)"
echo "  2. Run: bash build_and_run.sh"
echo ""
