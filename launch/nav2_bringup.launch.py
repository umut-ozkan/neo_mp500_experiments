import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from nav2_common.launch import RewrittenYaml

# Example (slam mode):
#   ros2 launch neo_mp500_experiments nav2_bringup.launch.py slam:=true
# Example (localization mode + saved map):
#   ros2 launch neo_mp500_experiments nav2_bringup.launch.py slam:=false map:=/path/to/map.yaml

def generate_launch_description():
    pkg_share = get_package_share_directory('neo_mp500_experiments')
    default_params_file = os.path.join(pkg_share, 'configs', 'nav2.yaml')

    bt_share = get_package_share_directory('nav2_bt_navigator')
    default_nav_to_pose_bt = os.path.join(
        bt_share, 'behavior_trees', 'navigate_to_pose_w_replanning_and_recovery.xml')
    default_nav_through_poses_bt = os.path.join(
        bt_share, 'behavior_trees', 'navigate_through_poses_w_replanning_and_recovery.xml')

    use_sim_time = LaunchConfiguration('use_sim_time')
    slam = LaunchConfiguration('slam')
    map_yaml = LaunchConfiguration('map')
    params_file = LaunchConfiguration('params_file')
    odom_topic = LaunchConfiguration('odom_topic')
    base_frame = LaunchConfiguration('base_frame')
    odom_frame = LaunchConfiguration('odom_frame')
    map_frame = LaunchConfiguration('map_frame')
    allow_reversing = LaunchConfiguration('allow_reversing')

    param_substitutions = {
        'use_sim_time': use_sim_time,
        'odom_topic': odom_topic,
        'base_frame_id': base_frame,
        'odom_frame_id': odom_frame,
        'global_frame_id': map_frame,
        'robot_base_frame': base_frame,
        'local_costmap.local_costmap.ros__parameters.global_frame': odom_frame,
        'global_costmap.global_costmap.ros__parameters.global_frame': map_frame,
        'behavior_server.ros__parameters.local_frame': odom_frame,
        'behavior_server.ros__parameters.global_frame': map_frame,
        'bt_navigator.ros__parameters.global_frame': map_frame,
        'bt_navigator.ros__parameters.default_nav_to_pose_bt_xml': default_nav_to_pose_bt,
        'bt_navigator.ros__parameters.default_nav_through_poses_bt_xml': default_nav_through_poses_bt,
        'map_server.ros__parameters.yaml_filename': map_yaml,
        'map_server.ros__parameters.frame_id': map_frame,
        'controller_server.ros__parameters.FollowPath.allow_reversing': allow_reversing,
    }

    configured_params = RewrittenYaml(
        source_file=params_file,
        param_rewrites=param_substitutions,
        convert_types=True,
    )

    controller_server = Node(
        package='nav2_controller',
        executable='controller_server',
        name='controller_server',
        output='screen',
        parameters=[configured_params],
        remappings=[('cmd_vel', 'cmd_vel_raw')],
    )

    planner_server = Node(
        package='nav2_planner',
        executable='planner_server',
        name='planner_server',
        output='screen',
        parameters=[configured_params],
    )

    smoother_server = Node(
        package='nav2_smoother',
        executable='smoother_server',
        name='smoother_server',
        output='screen',
        parameters=[configured_params],
    )

    bt_navigator = Node(
        package='nav2_bt_navigator',
        executable='bt_navigator',
        name='bt_navigator',
        output='screen',
        parameters=[configured_params],
    )

    behavior_server = Node(
        package='nav2_behaviors',
        executable='behavior_server',
        name='behavior_server',
        output='screen',
        parameters=[configured_params],
    )

    waypoint_follower = Node(
        package='nav2_waypoint_follower',
        executable='waypoint_follower',
        name='waypoint_follower',
        output='screen',
        parameters=[configured_params],
    )

    velocity_smoother = Node(
        package='nav2_velocity_smoother',
        executable='velocity_smoother',
        name='velocity_smoother',
        output='screen',
        parameters=[configured_params],
        remappings=[('cmd_vel', 'cmd_vel_raw'), ('cmd_vel_smoothed', 'cmd_vel')],
    )

    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[configured_params],
        condition=UnlessCondition(slam),
    )

    amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[configured_params],
        condition=UnlessCondition(slam),
    )

    lifecycle_nodes_navigation = [
        'controller_server',
        'planner_server',
        'smoother_server',
        'bt_navigator',
        'behavior_server',
        'waypoint_follower',
        'velocity_smoother',
    ]

    lifecycle_nodes_localization = ['map_server', 'amcl']

    lifecycle_manager_navigation = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_navigation',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'autostart': True,
            'node_names': lifecycle_nodes_navigation,
        }],
    )

    lifecycle_manager_localization = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'autostart': True,
            'node_names': lifecycle_nodes_localization,
        }],
        condition=UnlessCondition(slam),
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('slam', default_value='true'),
        DeclareLaunchArgument('map', default_value=''),
        DeclareLaunchArgument('params_file', default_value=default_params_file),
        DeclareLaunchArgument('odom_topic', default_value='/odometry/filtered'),
        DeclareLaunchArgument('base_frame', default_value='base_link'),
        DeclareLaunchArgument('odom_frame', default_value='odom'),
        DeclareLaunchArgument('map_frame', default_value='map'),
        DeclareLaunchArgument('allow_reversing', default_value='true'),
        controller_server,
        planner_server,
        smoother_server,
        bt_navigator,
        behavior_server,
        waypoint_follower,
        velocity_smoother,
        map_server,
        amcl,
        lifecycle_manager_navigation,
        lifecycle_manager_localization,
    ])
