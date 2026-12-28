from glob import glob

from setuptools import find_packages, setup

package_name = 'polimi_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='TF-Costantini',
    maintainer_email='tommasofabrizio.costantini@mail.polimi.it',
    description='The car interface and how the stack starts.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': ['joy_udp = polimi_bringup.joy_udp:main',
                                      'joy_remap = polimi_bringup.joy_remap:main',
                                      'joy_shaper = polimi_bringup.joy_shaper:main',
                                      'car_status = polimi_bringup.car_status:main']},
)
