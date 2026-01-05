from setuptools import find_packages, setup
from glob import glob
import os

package_name = 'neo_mp500_experiments'

def get_data_files():
    data_files = [
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        (
            'share/' + package_name,
            ['package.xml']
        ),
        (
            'share/' + package_name + '/launch',
            glob('launch/*.launch.py')
        ),
        (
            'share/' + package_name + '/worlds',
            glob('worlds/*')
        ),
    ]
    
    # Install configs while preserving directory structure
    config_files = []
    for root, dirs, files in os.walk('configs'):
        for file in files:
            config_files.append(os.path.join(root, file))
    if config_files:
        data_files.append(
            ('share/' + package_name + '/configs', config_files)
        )
    
    # Install urdf files while preserving directory structure
    urdf_files_by_dir = {}
    for root, dirs, files in os.walk('urdf'):
        for file in files:
            file_path = os.path.join(root, file)
            # Get relative path from 'urdf' directory
            rel_dir = os.path.relpath(root, 'urdf')
            if rel_dir == '.':
                target_dir = 'share/' + package_name + '/urdf'
            else:
                target_dir = 'share/' + package_name + '/urdf/' + rel_dir
            
            if target_dir not in urdf_files_by_dir:
                urdf_files_by_dir[target_dir] = []
            urdf_files_by_dir[target_dir].append(file_path)
    
    # Add all urdf directories to data_files
    for target_dir, files in urdf_files_by_dir.items():
        data_files.append((target_dir, files))
    
    return data_files

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=get_data_files(),
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='umut',
    maintainer_email='ozkanumut57@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'initial_spin = neo_mp500_experiments.initial_spin:main',
        ],
    },
)
