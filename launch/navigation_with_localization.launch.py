import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('neo_mp500_experiments')
    default_nav2_params = os.path.join(pkg_share, 'configs', 'nav2.yaml')
    default_robot_localization_params = os.path.join(
        pkg_share, 'configs', 'robot_localization.yaml')

    use_sim_time = LaunchConfiguration('use_sim_time')
    slam = LaunchConfiguration('slam')
    map_yaml = LaunchConfiguration('map')
    nav2_params_file = LaunchConfiguration('nav2_params_file')
    robot_localization_params_file = LaunchConfiguration('robot_localization_params_file')
    odom_topic = LaunchConfiguration('odom_topic')
    base_frame = LaunchConfiguration('base_frame')
    odom_frame = LaunchConfiguration('odom_frame')
    map_frame = LaunchConfiguration('map_frame')
    world_frame = LaunchConfiguration('world_frame')
    rviz_log_level = LaunchConfiguration('rviz_log_level')

    sim_world = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_share, 'launch', 'sim_world.launch.py')
        ),
        launch_arguments={
            'robot_namespace': LaunchConfiguration('robot_namespace'),
            'robot_type': LaunchConfiguration('robot_type'),
            'world': LaunchConfiguration('world'),
            'imu_enable': LaunchConfiguration('imu_enable'),
            'use_uss': LaunchConfiguration('use_uss'),
            'scanner_type': LaunchConfiguration('scanner_type'),
            'use_joint_state_publisher_gui': LaunchConfiguration(
                'use_joint_state_publisher_gui'),
            'display_mode': LaunchConfiguration('display_mode'),
            'rviz_config': LaunchConfiguration('rviz_config'),
            'rviz_log_level': rviz_log_level,
            'spawn_x': LaunchConfiguration('spawn_x'),
            'spawn_y': LaunchConfiguration('spawn_y'),
            'spawn_z': LaunchConfiguration('spawn_z'),
            'headless': LaunchConfiguration('headless'),
            'use_gt_map': LaunchConfiguration('use_gt_map'),
        }.items(),
    )

    robot_localization = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_share, 'launch', 'robot_localization.launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': robot_localization_params_file,
            'map_frame': map_frame,
            'odom_frame': odom_frame,
            'base_frame': base_frame,
            'world_frame': world_frame,
        }.items(),
    )

    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_share, 'launch', 'nav2_bringup.launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'slam': slam,
            'map': map_yaml,
            'params_file': nav2_params_file,
            'odom_topic': odom_topic,
            'base_frame': base_frame,
            'odom_frame': odom_frame,
            'map_frame': map_frame,
        }.items(),
    )

    dual_laser_merger = Node(
        package='dual_laser_merger',
        executable='dual_laser_merger_node',
        name='dual_laser_merger',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'laser_1_topic': LaunchConfiguration('laser_front_topic'),
            'laser_2_topic': LaunchConfiguration('laser_rear_topic'),
            'merged_scan_topic': LaunchConfiguration('merged_scan_topic'),
            'target_frame': base_frame,
            'queue_size': 50,
            'tolerance': 0.1,
        }],
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('slam', default_value='false'),
        DeclareLaunchArgument('map', default_value=''),
        DeclareLaunchArgument('nav2_params_file', default_value=default_nav2_params),
        DeclareLaunchArgument(
            'robot_localization_params_file',
            default_value=default_robot_localization_params,
        ),
        DeclareLaunchArgument('odom_topic', default_value='/odometry/filtered'),
        DeclareLaunchArgument('base_frame', default_value='base_link'),
        DeclareLaunchArgument('odom_frame', default_value='odom'),
        DeclareLaunchArgument('map_frame', default_value='map'),
        DeclareLaunchArgument('world_frame', default_value='odom'),
        DeclareLaunchArgument('robot_namespace', default_value=''),
        DeclareLaunchArgument('robot_type', default_value='mp_500'),
        DeclareLaunchArgument('world', default_value='office_env_large'),
        DeclareLaunchArgument('imu_enable', default_value='True'),
        DeclareLaunchArgument('use_uss', default_value='False'),
        DeclareLaunchArgument('scanner_type', default_value='sick_s300'),
        DeclareLaunchArgument('use_joint_state_publisher_gui', default_value='False'),
        DeclareLaunchArgument('display_mode', default_value='True'),
        DeclareLaunchArgument(
            'rviz_config',
            default_value=os.path.join(pkg_share, 'configs', 'full_robot.rviz'),
        ),
        DeclareLaunchArgument('rviz_log_level', default_value='warn'),
        DeclareLaunchArgument('spawn_x', default_value='-1.0'),
        DeclareLaunchArgument('spawn_y', default_value='-5.5'),
        DeclareLaunchArgument('spawn_z', default_value='0.2'),
        DeclareLaunchArgument('headless', default_value='False'),
        DeclareLaunchArgument('use_gt_map', default_value='False'),
        DeclareLaunchArgument('laser_front_topic', default_value='/lidar_front/scan_filtered'),
        DeclareLaunchArgument('laser_rear_topic', default_value='/lidar_rear/scan_filtered'),
        DeclareLaunchArgument('merged_scan_topic', default_value='/scan'),
        sim_world,
        dual_laser_merger,
        robot_localization,
        nav2_bringup,
    ])
