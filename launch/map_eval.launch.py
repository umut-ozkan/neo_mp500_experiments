import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    default_gt_yaml = os.path.join(os.getcwd(), 'maps', 'gt_map_v2.yaml')
    default_metrics_dir = os.path.join(os.getcwd(), 'metrics')

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('gt_map_yaml', default_value=default_gt_yaml),
        DeclareLaunchArgument('map_gt_topic', default_value='/map_gt'),
        DeclareLaunchArgument('map_gt_metadata_topic', default_value='/map_gt_metadata'),
        DeclareLaunchArgument('map_gt_frame', default_value='map_gt'),
        DeclareLaunchArgument('map_frame', default_value='map'),
        DeclareLaunchArgument('slam_map_topic', default_value='/map'),
        DeclareLaunchArgument(
            'csv_path',
            default_value=os.path.join(default_metrics_dir, 'map_eval.csv')),
        DeclareLaunchArgument('eval_rate_hz', default_value='1.0'),
        DeclareLaunchArgument('occ_thresh', default_value='65'),
        DeclareLaunchArgument('free_thresh', default_value='25'),
        DeclareLaunchArgument('roi_mode', default_value='overlap_only'),
        DeclareLaunchArgument('resample', default_value='true'),
        DeclareLaunchArgument('use_tf', default_value='true'),
        DeclareLaunchArgument('tolerant_dilation_cells', default_value='1'),
        DeclareLaunchArgument('time_horizon_sec', default_value='300.0'),
        DeclareLaunchArgument('start_time_mode', default_value='first_motion'),
        DeclareLaunchArgument('motion_topic', default_value='/odom'),
        DeclareLaunchArgument('motion_dist_thresh', default_value='0.05'),
        DeclareLaunchArgument('motion_vel_thresh', default_value='0.01'),
        DeclareLaunchArgument('png_dir', default_value=os.path.join(default_metrics_dir, 'png')),
        DeclareLaunchArgument('png_period_sec', default_value='10.0'),
        DeclareLaunchArgument('robot_frame', default_value='base_link'),
        DeclareLaunchArgument('publish_gt_tf', default_value='true'),
        DeclareLaunchArgument('gt_tf_x', default_value='1.0'),
        DeclareLaunchArgument('gt_tf_y', default_value='5.5'),
        DeclareLaunchArgument('gt_tf_z', default_value='0.0'),
        DeclareLaunchArgument('gt_tf_yaw', default_value='0.0'),

        Node(
            package='nav2_map_server',
            executable='map_server',
            name='map_server_gt',
            output='screen',
            parameters=[{
                'yaml_filename': LaunchConfiguration('gt_map_yaml'),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
                'frame_id': LaunchConfiguration('map_gt_frame'),
            }],
            remappings=[
                ('map', LaunchConfiguration('map_gt_topic')),
                ('map_metadata', LaunchConfiguration('map_gt_metadata_topic')),
            ],
        ),
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_map_eval',
            output='screen',
            parameters=[{
                'use_sim_time': LaunchConfiguration('use_sim_time'),
                'autostart': True,
                'node_names': ['map_server_gt'],
            }],
        ),

        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='map_gt_static_tf',
            output='screen',
            arguments=[
                '--x', LaunchConfiguration('gt_tf_x'),
                '--y', LaunchConfiguration('gt_tf_y'),
                '--z', LaunchConfiguration('gt_tf_z'),
                '--roll', '0',
                '--pitch', '0',
                '--yaw', LaunchConfiguration('gt_tf_yaw'),
                '--frame-id', LaunchConfiguration('map_frame'),
                '--child-frame-id', LaunchConfiguration('map_gt_frame'),
            ],
            condition=IfCondition(LaunchConfiguration('publish_gt_tf')),
        ),

        Node(
            package='map_evaluator',
            executable='map_evaluator_node',
            name='map_evaluator_node',
            output='screen',
            parameters=[{
                'slam_map_topic': LaunchConfiguration('slam_map_topic'),
                'gt_map_topic': LaunchConfiguration('map_gt_topic'),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
                'csv_path': LaunchConfiguration('csv_path'),
                'eval_rate_hz': LaunchConfiguration('eval_rate_hz'),
                'occ_thresh': LaunchConfiguration('occ_thresh'),
                'free_thresh': LaunchConfiguration('free_thresh'),
                'roi_mode': LaunchConfiguration('roi_mode'),
                'resample': LaunchConfiguration('resample'),
                'use_tf': LaunchConfiguration('use_tf'),
                'tolerant_dilation_cells': LaunchConfiguration('tolerant_dilation_cells'),
                'time_horizon_sec': LaunchConfiguration('time_horizon_sec'),
                'start_time_mode': LaunchConfiguration('start_time_mode'),
                'motion_topic': LaunchConfiguration('motion_topic'),
                'motion_dist_thresh': LaunchConfiguration('motion_dist_thresh'),
                'motion_vel_thresh': LaunchConfiguration('motion_vel_thresh'),
                'png_dir': LaunchConfiguration('png_dir'),
                'png_period_sec': LaunchConfiguration('png_period_sec'),
                'robot_frame': LaunchConfiguration('robot_frame'),
            }],
        ),
    ])
