from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import os


def generate_launch_description():
    pkg_share = get_package_share_directory('neo_mp500_experiments')
    default_params = os.path.join(pkg_share, 'configs', 'robot_localization.yaml')

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='True',
            description='Use simulation time'
        ),
        DeclareLaunchArgument(
            'params_file',
            default_value=default_params,
            description='Full path to the robot_localization parameters file'
        ),
        DeclareLaunchArgument(
            'map_frame',
            default_value='map',
            description='Map frame id'
        ),
        DeclareLaunchArgument(
            'odom_frame',
            default_value='odom',
            description='Odom frame id'
        ),
        DeclareLaunchArgument(
            'base_frame',
            default_value='base_link',
            description='Base frame id'
        ),
        DeclareLaunchArgument(
            'world_frame',
            default_value='odom',
            description='World frame id for EKF'
        ),
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node',
            output='screen',
            parameters=[
                LaunchConfiguration('params_file'),
                {
                    'use_sim_time': LaunchConfiguration('use_sim_time'),
                    'map_frame': LaunchConfiguration('map_frame'),
                    'odom_frame': LaunchConfiguration('odom_frame'),
                    'base_link_frame': LaunchConfiguration('base_frame'),
                    'world_frame': LaunchConfiguration('world_frame'),
                },
            ],
        ),
    ])
