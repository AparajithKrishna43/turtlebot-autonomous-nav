from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'rpi_sensors'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='developer',
    maintainer_email='developer@example.com',
    description='Raspberry Pi 5 sensor drivers — Pi Camera v1 and MPU6050 IMU',
    license='MIT',
    entry_points={
        'console_scripts': [
            'camera_node = rpi_sensors.camera_node:main',
            'imu_node = rpi_sensors.imu_node:main',
        ],
    },
)
