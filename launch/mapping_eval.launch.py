import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription, LaunchContext
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def execution_stage(context: LaunchContext):
    pkg_share = get_package_share_directory('neo_mp500_experiments')

    mode_val = LaunchConfiguration('mode').perform(context).strip()
    metrics_dir_val = LaunchConfiguration('metrics_dir').perform(context).strip()
    run_id_val = LaunchConfiguration('run_id').perform(context).strip()

    if run_id_val:
        csv_name = f'{mode_val}_{run_id_val}.csv'
        png_dir_name = f'png_{mode_val}_{run_id_val}'
    else:
        csv_name = f'{mode_val}.csv'
        png_dir_name = f'png_{mode_val}'

    csv_path = os.path.join(metrics_dir_val, csv_name)
    png_dir = os.path.join(metrics_dir_val, png_dir_name)

    use_multi = 'multi_lidar' in mode_val
    use_explore = 'explore' in mode_val

    scan_topic = '/scan' if use_multi else '/lidar_front/scan_filtered'
    allow_reversing_val = 'true' if use_multi else 'false'
    base_frame = LaunchConfiguration('base_frame').perform(context)
    use_sim_time_val = LaunchConfiguration('use_sim_time').perform(context).strip().lower() == 'true'
    pre_spin_enabled = LaunchConfiguration('pre_explore_spin').perform(context).strip().lower() == 'true'

    actions = []

    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_share, 'launch', 'sim_world.launch.py')
            ),
            launch_arguments={
                'world': LaunchConfiguration('world').perform(context),
                'spawn_x': LaunchConfiguration('spawn_x').perform(context),
                'spawn_y': LaunchConfiguration('spawn_y').perform(context),
                'spawn_z': LaunchConfiguration('spawn_z').perform(context),
                'headless': LaunchConfiguration('headless').perform(context),
                'use_gt_map': LaunchConfiguration('use_gt_map').perform(context),
                'rviz_log_level': LaunchConfiguration('rviz_log_level').perform(context),
            }.items(),
        )
    )

    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_share, 'launch', 'robot_localization.launch.py')
            ),
            launch_arguments={
                'use_sim_time': LaunchConfiguration('use_sim_time').perform(context),
                'map_frame': LaunchConfiguration('map_frame').perform(context),
                'odom_frame': LaunchConfiguration('odom_frame').perform(context),
                'base_frame': base_frame,
                'world_frame': LaunchConfiguration('odom_frame').perform(context),
            }.items(),
        )
    )

    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_share, 'launch', 'slam.launch.py')
            ),
            launch_arguments={
                'use_sim_time': LaunchConfiguration('use_sim_time').perform(context),
                'scan_topic': scan_topic,
                'base_frame': base_frame,
                'odom_frame': LaunchConfiguration('odom_frame').perform(context),
                'map_frame': LaunchConfiguration('map_frame').perform(context),
            }.items(),
        )
    )

    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_share, 'launch', 'nav2_bringup.launch.py')
            ),
            launch_arguments={
                'use_sim_time': LaunchConfiguration('use_sim_time').perform(context),
                'slam': 'true',
                'params_file': LaunchConfiguration('nav2_params').perform(context),
                'base_frame': base_frame,
                'odom_frame': LaunchConfiguration('odom_frame').perform(context),
                'map_frame': LaunchConfiguration('map_frame').perform(context),
                'allow_reversing': allow_reversing_val,
            }.items(),
        )
    )

    if use_multi:
        actions.append(
            Node(
                package='dual_laser_merger',
                executable='dual_laser_merger_node',
                name='dual_laser_merger',
                output='screen',
                parameters=[{
                    'use_sim_time': use_sim_time_val,
                    'laser_1_topic': '/lidar_front/scan_filtered',
                    'laser_2_topic': '/lidar_rear/scan_filtered',
                    'merged_scan_topic': '/scan',
                    'target_frame': base_frame,
                    'queue_size': 50,
                    'tolerance': 0.1,
                }],
            )
        )

    if use_explore:
        explore_launch = os.path.join(
            get_package_share_directory('explore_lite'),
            'launch',
            'explore.launch.py',
        )
        explore_action = IncludeLaunchDescription(
            PythonLaunchDescriptionSource(explore_launch),
            launch_arguments={
                'use_sim_time': LaunchConfiguration('use_sim_time').perform(context),
            }.items(),
        )

        if pre_spin_enabled:
            spin_node = Node(
                package='neo_mp500_experiments',
                executable='initial_spin',
                name='initial_spin',
                output='screen',
                parameters=[{
                    'use_sim_time': use_sim_time_val,
                    'cmd_vel_topic': LaunchConfiguration('spin_cmd_vel_topic').perform(context),
                    'angle_deg': float(LaunchConfiguration('spin_angle_deg').perform(context)),
                    'angular_speed': float(LaunchConfiguration('spin_angular_speed').perform(context)),
                    'pause_sec': float(LaunchConfiguration('spin_pause_sec').perform(context)),
                    'start_delay_sec': float(LaunchConfiguration('spin_start_delay_sec').perform(context)),
                    'return_to_start': LaunchConfiguration('spin_return_to_start').perform(context).strip().lower() == 'true',
                    'publish_rate_hz': float(LaunchConfiguration('spin_publish_rate_hz').perform(context)),
                    'wait_for_map': LaunchConfiguration('spin_wait_for_map').perform(context).strip().lower() == 'true',
                    'map_topic': LaunchConfiguration('spin_wait_map_topic').perform(context),
                    'wait_timeout_sec': float(LaunchConfiguration('spin_wait_timeout_sec').perform(context)),
                    'forward_distance_m': float(LaunchConfiguration('spin_forward_distance_m').perform(context)),
                    'linear_speed': float(LaunchConfiguration('spin_linear_speed').perform(context)),
                    'forward_pause_sec': float(LaunchConfiguration('spin_forward_pause_sec').perform(context)),
                }],
            )
            actions.append(spin_node)
            actions.append(
                RegisterEventHandler(
                    OnProcessExit(
                        target_action=spin_node,
                        on_exit=[explore_action],
                    )
                )
            )
        else:
            actions.append(explore_action)

    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_share, 'launch', 'map_eval.launch.py')
            ),
            launch_arguments={
                'use_sim_time': LaunchConfiguration('use_sim_time').perform(context),
                'gt_map_yaml': LaunchConfiguration('gt_map_yaml').perform(context),
                'map_gt_frame': LaunchConfiguration('map_gt_frame').perform(context),
                'map_frame': LaunchConfiguration('map_frame').perform(context),
                'slam_map_topic': LaunchConfiguration('slam_map_topic').perform(context),
                'csv_path': csv_path,
                'eval_rate_hz': LaunchConfiguration('eval_rate_hz').perform(context),
                'occ_thresh': LaunchConfiguration('occ_thresh').perform(context),
                'free_thresh': LaunchConfiguration('free_thresh').perform(context),
                'roi_mode': LaunchConfiguration('roi_mode').perform(context),
                'resample': LaunchConfiguration('resample').perform(context),
                'use_tf': LaunchConfiguration('use_tf').perform(context),
                'tolerant_dilation_cells': LaunchConfiguration('tolerant_dilation_cells').perform(context),
                'time_horizon_sec': LaunchConfiguration('time_horizon_sec').perform(context),
                'start_time_mode': LaunchConfiguration('start_time_mode').perform(context),
                'motion_topic': LaunchConfiguration('motion_topic').perform(context),
                'motion_dist_thresh': LaunchConfiguration('motion_dist_thresh').perform(context),
                'motion_vel_thresh': LaunchConfiguration('motion_vel_thresh').perform(context),
                'png_dir': png_dir,
                'png_period_sec': LaunchConfiguration('png_period_sec').perform(context),
                'robot_frame': base_frame,
                'publish_gt_tf': LaunchConfiguration('publish_gt_tf').perform(context),
                'gt_tf_x': LaunchConfiguration('gt_tf_x').perform(context),
                'gt_tf_y': LaunchConfiguration('gt_tf_y').perform(context),
                'gt_tf_z': LaunchConfiguration('gt_tf_z').perform(context),
                'gt_tf_yaw': LaunchConfiguration('gt_tf_yaw').perform(context),
            }.items(),
        )
    )

    return actions


def generate_launch_description():
    pkg_share = get_package_share_directory('neo_mp500_experiments')
    default_nav2_params = os.path.join(pkg_share, 'configs', 'nav2.yaml')
    default_gt_yaml = os.path.join(os.getcwd(), 'maps', 'gt_map_v2.yaml')
    default_metrics_dir = os.path.join(os.getcwd(), 'metrics')
    return LaunchDescription([
        DeclareLaunchArgument(
            'mode',
            default_value='single_lidar_explore',
            description='single_lidar_explore | single_lidar_manual | '
                        'multi_lidar_explore | multi_lidar_manual'),
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('world', default_value='office_env_large'),
        DeclareLaunchArgument('spawn_x', default_value='-1.0'),
        DeclareLaunchArgument('spawn_y', default_value='-5.5'),
        DeclareLaunchArgument('spawn_z', default_value='0.2'),
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('use_gt_map', default_value='false'),
        DeclareLaunchArgument('rviz_log_level', default_value='warn'),
        DeclareLaunchArgument('map_frame', default_value='map'),
        DeclareLaunchArgument('odom_frame', default_value='odom'),
        DeclareLaunchArgument('base_frame', default_value='base_link'),
        DeclareLaunchArgument('nav2_params', default_value=default_nav2_params),
        DeclareLaunchArgument('metrics_dir', default_value=default_metrics_dir),
        DeclareLaunchArgument('run_id', default_value=''),
        DeclareLaunchArgument('gt_map_yaml', default_value=default_gt_yaml),
        DeclareLaunchArgument('map_gt_frame', default_value='map_gt'),
        DeclareLaunchArgument('slam_map_topic', default_value='/map'),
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
        DeclareLaunchArgument('png_period_sec', default_value='10.0'),
        DeclareLaunchArgument('publish_gt_tf', default_value='true'),
        DeclareLaunchArgument('gt_tf_x', default_value='1.0'),
        DeclareLaunchArgument('gt_tf_y', default_value='5.5'),
        DeclareLaunchArgument('gt_tf_z', default_value='0.0'),
        DeclareLaunchArgument('gt_tf_yaw', default_value='0.0'),
        DeclareLaunchArgument('pre_explore_spin', default_value='false'),
        DeclareLaunchArgument('spin_cmd_vel_topic', default_value='/cmd_vel'),
        DeclareLaunchArgument('spin_angle_deg', default_value='45.0'),
        DeclareLaunchArgument('spin_angular_speed', default_value='0.5'),
        DeclareLaunchArgument('spin_pause_sec', default_value='0.2'),
        DeclareLaunchArgument('spin_start_delay_sec', default_value='1.0'),
        DeclareLaunchArgument('spin_return_to_start', default_value='true'),
        DeclareLaunchArgument('spin_publish_rate_hz', default_value='20.0'),
        DeclareLaunchArgument('spin_wait_for_map', default_value='true'),
        DeclareLaunchArgument('spin_wait_map_topic', default_value='/map'),
        DeclareLaunchArgument('spin_wait_timeout_sec', default_value='0.0'),
        DeclareLaunchArgument('spin_forward_distance_m', default_value='2.0'),
        DeclareLaunchArgument('spin_linear_speed', default_value='0.2'),
        DeclareLaunchArgument('spin_forward_pause_sec', default_value='0.2'),
        OpaqueFunction(function=execution_stage),
    ])
