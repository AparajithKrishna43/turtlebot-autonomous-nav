"""
config.py — Hardware Pin Configuration
=======================================
Edit this file to match YOUR wiring on the Raspberry Pi.
All pin numbers use BCM (GPIO number) numbering, NOT physical pin numbers.

To find your BCM numbers, run:
    pinout
on the Raspberry Pi terminal.
"""

# ── L298N Motor Driver ─────────────────────────────────────────────────────
# Connect these to whichever GPIO pins you used on your RPi 4.
# ENA and ENB MUST be hardware PWM capable:
#   Hardware PWM pins on RPi 4: GPIO 12, 13, 18, 19
MOTOR = {
    "ENA": 12,   # Left motor PWM  → must be a hardware PWM pin
    "IN1": 20,   # Left motor direction A
    "IN2": 21,   # Left motor direction B
    "ENB": 13,   # Right motor PWM → must be a hardware PWM pin
    "IN3": 24,   # Right motor direction A
    "IN4": 25,   # Right motor direction B
    "DEFAULT_SPEED": 60,   # Duty cycle 0-100 (60 = 60% power)
    "PWM_FREQ": 1000,      # Hz
}

# ── MPU6050 (I2C) ──────────────────────────────────────────────────────────
# I2C always uses GPIO 2 (SDA) and GPIO 3 (SCL) on RPi.
# You only need to set the I2C bus number and address.
#   AD0 pin LOW  → address = 0x68 (default)
#   AD0 pin HIGH → address = 0x69
IMU = {
    "I2C_BUS": 1,       # Almost always 1 on RPi 4
    "ADDRESS": 0x68,    # 0x68 if AD0 is LOW, 0x69 if AD0 is HIGH
    "AUTO_DETECT": True,  # If True, scans I2C bus to find MPU6050 automatically
}

# ── Pi Camera ──────────────────────────────────────────────────────────────
# Camera uses the CSI ribbon cable port — no GPIO pins needed.
CAMERA = {
    "WIDTH": 640,
    "HEIGHT": 480,
    "FPS": 30,
    "JPEG_QUALITY": 80,
}
