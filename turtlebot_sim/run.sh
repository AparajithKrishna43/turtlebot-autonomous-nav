#!/bin/bash
# ============================================================================
# TurtleBot Sim — Unified Run Script
# ============================================================================
# Launches the full simulation stack.
# Each component opens in its own terminal tab/window.
#
# Usage:
#   bash run.sh              # Basic mode: Gazebo + RViz
#   bash run.sh slam         # SLAM mode:  Gazebo + SLAM + Nav2 + RViz
#   bash run.sh auto         # Auto mode:  Gazebo + SLAM + RViz + Autonomous driving
#   bash run.sh build        # Rebuild first, then launch basic mode
#   bash run.sh auto build   # Rebuild first, then launch auto mode
# ============================================================================

set -e

# ── Configuration ──────────────────────────────────────────────────────────
WORKSPACE="$HOME/turtlebot_ws"
PKG_SOURCE="/mnt/d/Project/turtlebot_sim"

# ── Parse arguments ────────────────────────────────────────────────────────
MODE="basic"
DO_BUILD=false

for arg in "$@"; do
    case "$arg" in
        slam)  MODE="slam" ;;
        auto)  MODE="auto" ;;
        build) DO_BUILD=true ;;
        *)     echo "Unknown argument: $arg"; echo "Usage: bash run.sh [slam|auto] [build]"; exit 1 ;;
    esac
done

# ── Source ROS 2 ───────────────────────────────────────────────────────────
source /opt/ros/humble/setup.bash

# ── Ensure workspace exists ───────────────────────────────────────────────
mkdir -p "$WORKSPACE/src"
if [ ! -L "$WORKSPACE/src/turtlebot_sim" ]; then
    ln -sf "$PKG_SOURCE" "$WORKSPACE/src/turtlebot_sim"
fi

# ── Build if requested ────────────────────────────────────────────────────
if [ "$DO_BUILD" = true ]; then
    echo "🔨 Building turtlebot_sim..."
    cd "$WORKSPACE"
    colcon build --packages-select turtlebot_sim --symlink-install
    echo "✅ Build complete."
fi

# ── Source workspace ──────────────────────────────────────────────────────
source "$WORKSPACE/install/setup.bash"

# ── Sync clock ────────────────────────────────────────────────────────────
sudo hwclock -s 2>/dev/null || true

# ── Launch ────────────────────────────────────────────────────────────────
echo ""
echo "============================================"
if [ "$MODE" = "slam" ]; then
    echo "  🗺️  Launching SLAM + Nav2 Mode"
    echo "============================================"
    echo ""
    echo "  Gazebo + SLAM Toolbox + Nav2 + RViz2"
    echo "  Use '2D Goal Pose' in RViz to send navigation goals"
    echo ""
    LAUNCH_FILE="slam_nav.launch.py"
elif [ "$MODE" = "auto" ]; then
    echo "  🚀 Launching Autonomous Navigation Mode"
    echo "============================================"
    echo ""
    echo "  Gazebo + SLAM Toolbox + RViz2 + Auto-Drive"
    echo "  The robot will explore and avoid obstacles on its own."
    echo ""
    LAUNCH_FILE="autonomous.launch.py"
else
    echo "  🤖 Launching Basic Simulation Mode"
    echo "============================================"
    echo ""
    echo "  Gazebo + RViz2 (no SLAM/Nav2)"
    echo ""
    LAUNCH_FILE="bringup.launch.py"
fi

echo "  Press Ctrl+C to stop all nodes."
echo ""

ros2 launch turtlebot_sim "$LAUNCH_FILE"
