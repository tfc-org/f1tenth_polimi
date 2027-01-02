from setuptools import find_packages, setup

package_name = 'polimi_joy'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='TF-Costantini',
    maintainer_email='tommasofabrizio.costantini@mail.polimi.it',
    description='From the gamepad to driving commands.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': ['joy_remap = polimi_joy.joy_remap:main',
                                      'joy_shaper = polimi_joy.joy_shaper:main']},
)
