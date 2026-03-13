import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # ── Package paths ──────────────────────────────────────────────
    pkg_share = get_package_share_directory('turtlebot_sim')
    gazebo_ros_share = get_package_share_directory('gazebo_ros')

    # ── File paths ─────────────────────────────────────────────────
    urdf_file = os.path.join(pkg_share, 'urdf', 'turtlebot.urdf.xacro')
    world_file = os.path.join(pkg_share, 'worlds', 'obstacles.world')
    rviz_config = os.path.join(pkg_share, 'rviz', 'slam_config.rviz')
    slam_params = os.path.join(pkg_share, 'config', 'slam_params.yaml')
    nav2_params = os.path.join(pkg_share, 'config', 'nav2_params.yaml')

    # ── Launch arguments ───────────────────────────────────────────
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    enable_nav2 = LaunchConfiguration('enable_nav2', default='true')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock if true'
    )

    declare_enable_nav2 = DeclareLaunchArgument(
        'enable_nav2',
        default_value='true',
        description='Enable Nav2 autonomous navigation stack'
    )

    # ── Process xacro ──────────────────────────────────────────────
    robot_description_content = Command(['xacro ', urdf_file])
    robot_description = ParameterValue(robot_description_content, value_type=str)

    # ── Nodes ──────────────────────────────────────────────────────

    # 1. Robot State Publisher
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': use_sim_time,
        }],
        output='screen',
    )

    # 2. Gazebo Server
    gazebo_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_ros_share, 'launch', 'gzserver.launch.py')
        ),
        launch_arguments={'world': world_file}.items(),
    )

    # 3. Gazebo Client (GUI)
    gazebo_client = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_ros_share, 'launch', 'gzclient.launch.py')
        ),
    )

    # 4. Spawn the robot entity into Gazebo (delayed for WSL)
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description',
            '-entity', 'turtlebot',
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.02',
            '-timeout', '120',
        ],
        output='screen',
    )

    # 5. SLAM Toolbox (online async mapping)
    slam_toolbox_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        parameters=[slam_params, {'use_sim_time': use_sim_time}],
        output='screen',
    )

    # 6. Nav2 Bringup
    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('nav2_bringup'),
                'launch', 'navigation_launch.py'
            )
        ),
        launch_arguments={
            'use_sim_time': 'true',
            'params_file': nav2_params,
        }.items(),
    )

    # 7. RViz2 with SLAM/Nav2 config
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen',
    )

    # ── Launch Description ─────────────────────────────────────────
    return LaunchDescription([
        declare_use_sim_time,
        declare_enable_nav2,
        robot_state_publisher_node,
        gazebo_server,
        gazebo_client,
        # Delayed actions for WSL performance
        TimerAction(period=10.0, actions=[spawn_entity]),
        TimerAction(period=15.0, actions=[slam_toolbox_node]),
        TimerAction(period=18.0, actions=[nav2_bringup]),
        TimerAction(period=20.0, actions=[rviz_node]),
    ])
