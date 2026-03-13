#!/bin/bash
# ============================================================================
# Build & Run Script for turtlebot_sim
# ============================================================================
# This script creates a colcon workspace, builds the package, and launches
# the full simulation stack.
#
# Usage: bash build_and_run.sh
# ============================================================================

set -e

# Source ROS 2
source /opt/ros/humble/setup.bash

# ── Configuration ──────────────────────────────────────────────────────────
# Path to the turtlebot_sim package (mounted from Windows)
PACKAGE_SOURCE="/mnt/d/Project/turtlebot_sim"
WORKSPACE="$HOME/turtlebot_ws"

echo "============================================"
echo "  TurtleBot Sim — Build & Run"
echo "============================================"
echo ""

# ── 1. Create workspace ───────────────────────────────────────────────────
echo "[1/4] Setting up colcon workspace at $WORKSPACE ..."
mkdir -p "$WORKSPACE/src"

# Symlink the package into the workspace src directory
if [ ! -L "$WORKSPACE/src/turtlebot_sim" ]; then
  ln -sf "$PACKAGE_SOURCE" "$WORKSPACE/src/turtlebot_sim"
  echo "  → Symlinked $PACKAGE_SOURCE → $WORKSPACE/src/turtlebot_sim"
else
  echo "  → Symlink already exists."
fi

# ── 2. Build ──────────────────────────────────────────────────────────────
echo "[2/4] Building with colcon..."
cd "$WORKSPACE"
colcon build --packages-select turtlebot_sim --symlink-install
echo "  → Build complete."

# ── 3. Source the workspace ───────────────────────────────────────────────
echo "[3/4] Sourcing workspace..."
source "$WORKSPACE/install/setup.bash"

# Add workspace sourcing to .bashrc if not already present
if ! grep -q "source $WORKSPACE/install/setup.bash" ~/.bashrc; then
  echo "source $WORKSPACE/install/setup.bash" >> ~/.bashrc
fi

# ── 4. Sync clock (fixes TF extrapolation errors in WSL) ─────────────────
echo "[4/4] Syncing hardware clock..."
sudo hwclock -s 2>/dev/null || echo "  → hwclock sync skipped (not critical)"

echo ""
echo "============================================"
echo "  ✅ Build successful!"
echo "============================================"
echo ""
echo "Launching the simulation..."
echo "  (Press Ctrl+C to stop all nodes)"
echo ""

# ── 5. Launch ─────────────────────────────────────────────────────────────
ros2 launch turtlebot_sim bringup.launch.py
