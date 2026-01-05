# neo_mp500_experiments

This package contains experiments for the MP-500 platform in Gazebo and ROS 2.
The goal is to complete the tasks listed below and provide repeatable launch
commands for each one.

## Prerequisites

- ROS 2 Jazzy
- Gazebo (ros_gz_sim)
- Required packages in this workspace:
  - explore_lite
  - slam_toolbox
  - nav2
  - robot_localization
  - dual_laser_merger
  - teleop_twist_joy
  - lidar_auto_docking

Build and source:

```bash
cd ~/ros2_ws/neobotix_ws
colcon build --symlink-install
source install/setup.zsh
```

If you use Fuel model caches, keep these in your shell init:

```bash
export GZ_SIM_RESOURCE_PATH=$HOME/.gz/fuel/fuel.gazebosim.org/openrobotics/models
export GZ_SIM_RESOURCE_PATH=$HOME/.gz/fuel/fuel.ignitionrobotics.org/custom/models:$GZ_SIM_RESOURCE_PATH
export GZ_SIM_RESOURCE_PATH=$HOME/.gz/fuel/fuel.ignitionrobotics.org/openrobotics/models:$GZ_SIM_RESOURCE_PATH
export GZ_SIM_RESOURCE_PATH=$HOME/.gz/gazebo_models:$GZ_SIM_RESOURCE_PATH
```

## Task 1: Explore the environment as fast as possible

The `mapping_eval.launch.py` entrypoint runs:
sim world -> robot_localization -> slam_toolbox -> nav2 -> (optional) explore_lite
and collects metrics.

### a) Autonomous exploration (explore_lite)

Single lidar:

```bash
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=single_lidar_explore run_id:=trial01 pre_explore_spin:=true
```

Multi lidar:

```bash
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=multi_lidar_explore run_id:=trial01 pre_explore_spin:=true
```

You can also run explore_lite directly:

```bash
ros2 launch explore_lite explore.launch.py
```

### b) Manual exploration (user-driven)

Start mapping without auto exploration:

Single lidar:

```bash
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=single_lidar_manual run_id:=trial01
```

Multi lidar:

```bash
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=multi_lidar_manual run_id:=trial01
```

Teleop examples:

```bash
ros2 launch teleop_twist_joy teleop-launch.py
ros2 launch teleop_twist_joy teleop-launch.py joy_config:=xbox joy_dev:=0
```

### c) Compare mapping performance (4 cases)

Run all four modes with unique run IDs, then compare:

```bash
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=single_lidar_explore run_id:=trial02 pre_explore_spin:=true
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=single_lidar_manual run_id:=trial02 pre_explore_spin:=true
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=multi_lidar_explore run_id:=trial02 pre_explore_spin:=true
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=multi_lidar_manual run_id:=trial02 pre_explore_spin:=true
```

Outputs:

- CSV: `./metrics/<mode>_<run_id>.csv`
- PNGs: `./metrics/png_<mode>_<run_id>/`

Set a ground-truth map if needed:

```bash
ros2 launch neo_mp500_experiments mapping_eval.launch.py \
  mode:=multi_lidar_explore run_id:=trial03 \
  gt_map_yaml:=/path/to/gt_map_v2.yaml
```

## Task 3: Navigate autonomously with localization (nav2 + robot_localization)

Use a saved map (YAML) and run navigation with sensor fusion:

```bash
ros2 launch neo_mp500_experiments navigation_with_localization.launch.py \
  slam:=false \
  map:=/home/umut/ros2_ws/neobotix_ws/maps/gt_map_v2.yaml \
  world:=office_env_large \
  use_sim_time:=true
```

You can also run components directly:

```bash
ros2 launch neo_mp500_experiments robot_localization.launch.py
ros2 launch neo_mp500_experiments nav2_bringup.launch.py \
  slam:=false map:=/path/to/map.yaml
```

## Task 4: Docking to a target with high accuracy (< 1 cm error)

Bring up the world, then use the docking stack:

```bash
ros2 launch neo_mp500_experiments sim_world.launch.py world:=office_env_large
ros2 launch lidar_auto_docking dockpose_saver_launch.py
ros2 launch lidar_auto_docking dockrobot_launch.py
ros2 launch lidar_auto_docking undock_robot_launch.py
```

Alternate docking entrypoint:

```bash
ros2 launch lidar_auto_docking nav2_dock.launch.py
```
