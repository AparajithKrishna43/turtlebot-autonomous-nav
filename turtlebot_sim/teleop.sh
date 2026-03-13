#!/bin/bash
# ============================================================================
# TurtleBot Sim — Teleop Launcher
# ============================================================================
# Opens teleop_twist_keyboard to manually drive the robot.
# Run this in a SEPARATE terminal while the simulation is running.
#
# Usage: bash teleop.sh
# ============================================================================

source /opt/ros/humble/setup.bash
source "$HOME/turtlebot_ws/install/setup.bash" 2>/dev/null || true

echo "============================================"
echo "  🎮 TurtleBot Teleop Controller"
echo "============================================"
echo ""
echo "  Controls:"
echo "    i/,   — Forward / Backward"
echo "    j/l   — Turn Left / Turn Right"
echo "    k     — Stop"
echo "    q/z   — Increase / Decrease speed"
echo ""
echo "  Press Ctrl+C to exit."
echo ""

ros2 run teleop_twist_keyboard teleop_twist_keyboard
