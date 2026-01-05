import launch
from ament_index_python.packages import get_package_share_directory, PackageNotFoundError
from launch import LaunchDescription, LaunchContext
from launch.actions import (
    DeclareLaunchArgument, 
    IncludeLaunchDescription,
    AppendEnvironmentVariable,
    OpaqueFunction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import os
import xacro

def execution_stage(context: LaunchContext,
                    robot_namespace,
                    robot_type,
                    world,
                    imu_enable,
                    uss_enable,
                    scanner_type,
                    use_joint_state_publisher_gui,
                    display_mode,
                    rviz_config,
                    rviz_log_level,
                    spawn_x,
                    spawn_y,
                    spawn_z,
                    headless,
                    use_gt_map):    

    launch_actions = []

    # Resolve launch arguments
    robot_typ = str(robot_type.perform(context))
    world_name = str(world.perform(context))
    use_sim_time = True
    spawn_x_val = str(spawn_x.perform(context))
    spawn_y_val = str(spawn_y.perform(context))
    spawn_z_val = str(spawn_z.perform(context))
    headless_val = headless.perform(context).lower() == 'true'
    use_gt_map_val = use_gt_map.perform(context).lower() == 'true'
    rviz_config_file = str(rviz_config.perform(context))
    rviz_log_level_val = str(rviz_log_level.perform(context))

    experiments_dir = get_package_share_directory('neo_mp500_experiments')
    world_path = os.path.join(experiments_dir, 'worlds', f'{world_name}.sdf')
    if use_gt_map_val:
        gt_world_path = os.path.join(
            experiments_dir, 'worlds', f'{world_name}_gt.sdf')
        if os.path.exists(gt_world_path):
            default_world_path = gt_world_path
        else:
            print(f'[neo_mp500_experiments] GT map requested but '
                  f'{gt_world_path} not found; continuing without GT map.')
            use_gt_map_val = False
            default_world_path = world_path
    else:
        default_world_path = world_path
    bridge_config_file = os.path.join(experiments_dir, 'configs', 'gz_bridge_config.yaml')
    urdf = os.path.join(experiments_dir, 'urdf', 'mp_500.urdf.xacro')

    # The urdf arguments are different for each robot type
    xacro_args = {
        'use_gz': 'true', # To force set fixed wheel joints
        'use_imu': imu_enable.perform(context),
        'use_uss': uss_enable.perform(context),
        'scanner_type': scanner_type.perform(context),
        'force_abs_paths': 'true',
    }

    # Get the robot description xacro file based on the robot type
    robot_description_file = xacro.process_file(urdf,mappings=xacro_args).toxml()
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        name='spawn_model',
        output='screen',
        arguments=[
            '-topic', "robot_description",
            '-name', robot_typ,
            '-x', spawn_x_val,
            '-y', spawn_y_val,
            '-z', spawn_z_val])

    # Build gz_args string
    gz_args_str = f'-r {default_world_path}'
    if headless_val:
        gz_args_str += ' -s'  # Server-only mode (headless)

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')
        )
        , launch_arguments={'gz_args': gz_args_str}.items()
      )

    start_robot_state_publisher_cmd = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time, 
                    'robot_description': robot_description_file}]
    )

    rviz_bringup_cmd = Node(
        package='rviz2',
        namespace='',
        executable='rviz2',
        name='rviz2',
        arguments=[
            '-d', rviz_config_file,
            '--ros-args', '--log-level', rviz_log_level_val,
        ],
    )

    gz_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='parameter_bridge',
        output='screen',
        parameters=[{'config_file': bridge_config_file}])

    gz_occupancy_bridge = Node(
        package='gz_gt_occupancy_map',
        executable='gz_occupancy_grid_bridge',
        name='gz_occupancy_grid_bridge',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'input_topic': '/map_gz',
            'output_topic': '/map',
            'frame_id': 'map',
        }],
    )

    # Set environment variable
    try:
        neo_mp_500_2_share = get_package_share_directory('neo_mp_500-2')
        neo_mp_500_2_share_parent = os.path.dirname(neo_mp_500_2_share)
    except PackageNotFoundError:
        neo_mp_500_2_share_parent = ''
    
    env_var_value = (
        os.path.join(experiments_dir, 'worlds') +
        ':' +
        os.path.join(get_package_share_directory('neo_gz_worlds'), 'models') +
        ':' +
        os.path.dirname(urdf) +
        ':' +
        os.path.dirname(get_package_share_directory('mp_components'))
    )
    
    if neo_mp_500_2_share_parent:
        env_var_value += ':' + neo_mp_500_2_share_parent

    set_env_vars_resources = AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', env_var_value)
    gz_gt_occupancy_map_share = get_package_share_directory('gz_gt_occupancy_map')
    gz_gt_occupancy_map_lib = os.path.abspath(os.path.join(gz_gt_occupancy_map_share, '..', 'lib'))
    set_env_vars_plugins = AppendEnvironmentVariable('GZ_SIM_SYSTEM_PLUGIN_PATH', gz_gt_occupancy_map_lib)

    launch_actions.append(set_env_vars_resources)
    launch_actions.append(start_robot_state_publisher_cmd)
    launch_actions.append(gz_sim)
    launch_actions.append(gz_bridge)
    if use_gt_map_val:
        launch_actions.append(set_env_vars_plugins)
        launch_actions.append(gz_occupancy_bridge)
    launch_actions.append(rviz_bringup_cmd)
    launch_actions.append(spawn_robot)

    return launch_actions

def generate_launch_description():

    declare_namespace_cmd = DeclareLaunchArgument(
            'robot_namespace', default_value='', description='Top-level namespace'
        )

    declare_robot_type_arg = DeclareLaunchArgument(
            'robot_type', 
            default_value='mp_500',
            choices=['mp_500'],
            description='Robot type'
        )

    declare_world_name_arg = DeclareLaunchArgument(
            'world',
            default_value='office_env_large',
            choices=['', 'neo_workshop', 'empty', 'office_env_large'],
            description='Simulation world to load'
        )

    declare_imu_cmd = DeclareLaunchArgument(
            'imu_enable', default_value='True',
            description='Enable IMU - Options: True/False'
        )

    declare_realsense_cmd = DeclareLaunchArgument(
            'd435_enable', default_value='False',
            description='Enable Intel RealSense D435 camera if true\n'
                        '\tSupported Robots [mpo-700, mpo-500, mp-400]'
        )

    declare_use_uss_cmd = DeclareLaunchArgument(
            'use_uss', default_value='False',
            description='Enable Ultrasonic sensors if true\n'
                        '\tSupported Robots [mp-500, mp-400]'
        )

    declare_scanner_type_cmd = DeclareLaunchArgument(
            'scanner_type', default_value='sick_s300',
            choices=['', 'sick_s300', 'sick_microscan3'],
            description='Type of laser scanner to use\n\t'
        )

    declare_use_joint_state_publisher_gui_arg = DeclareLaunchArgument(
            'use_joint_state_publisher_gui', default_value='False',
            description='Use joint state publisher gui if True (True/False)'
        )

    declare_use_display_mode_cmd = DeclareLaunchArgument(
            'display_mode', default_value='True',
            description='Disable robot and joint state publishers if true (True/False)'
        )

    declare_rviz_cfg_arg = DeclareLaunchArgument(
            'rviz_config',
            default_value=os.path.join(
                get_package_share_directory('neo_mp500_experiments'),
                'configs', 'full_robot.rviz'),
            description='Full path to an RViz config file'
        )

    declare_rviz_log_level_arg = DeclareLaunchArgument(
            'rviz_log_level',
            default_value='warn',
            description='RViz log level (debug|info|warn|error|fatal)'
        )

    declare_spawn_x_cmd = DeclareLaunchArgument(
            'spawn_x', default_value='-1.0',
            description='X position for robot spawn'
        )

    declare_spawn_y_cmd = DeclareLaunchArgument(
            'spawn_y', default_value='-5.5',
            description='Y position for robot spawn'
        )

    declare_spawn_z_cmd = DeclareLaunchArgument(
            'spawn_z', default_value='0.2',
            description='Z position for robot spawn'
        )

    declare_headless_cmd = DeclareLaunchArgument(
            'headless', default_value='False',
            description='Run Gazebo in headless mode (no GUI) - Options: True/False'
        )

    declare_use_gt_map_cmd = DeclareLaunchArgument(
            'use_gt_map', default_value='False',
            description='Enable ground-truth map generation (gz_gt_occupancy_map)'
        )

    opq_function = OpaqueFunction(
        function=execution_stage,
        args=[
            LaunchConfiguration('robot_namespace'),
            LaunchConfiguration('robot_type'),
            LaunchConfiguration('world'),
            LaunchConfiguration('imu_enable'),
            LaunchConfiguration('use_uss'),
            LaunchConfiguration('scanner_type'),
            LaunchConfiguration('use_joint_state_publisher_gui'),
            LaunchConfiguration('display_mode'),
            LaunchConfiguration('rviz_config'),
            LaunchConfiguration('rviz_log_level'),
            LaunchConfiguration('spawn_x'),
            LaunchConfiguration('spawn_y'),
            LaunchConfiguration('spawn_z'),
            LaunchConfiguration('headless'),
            LaunchConfiguration('use_gt_map'),
        ])

    return LaunchDescription([
        declare_namespace_cmd,
        declare_robot_type_arg,
        declare_world_name_arg,
        declare_imu_cmd,
        declare_use_uss_cmd,
        declare_scanner_type_cmd,
        declare_use_joint_state_publisher_gui_arg,
        declare_use_display_mode_cmd,
        declare_rviz_cfg_arg,
        declare_rviz_log_level_arg,
        declare_spawn_x_cmd,
        declare_spawn_y_cmd,
        declare_spawn_z_cmd,
        declare_headless_cmd,
        declare_use_gt_map_cmd,
        opq_function
    ])
