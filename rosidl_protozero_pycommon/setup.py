from setuptools import find_packages, setup

package_name = 'rosidl_protozero_pycommon'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Alessandro Biaggi',
    maintainer_email='biaggi.alessandro.official@gmail.com',
    description='Common Python functions used by rosidl_protozero packages.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'case_style = rosidl_protozero_pycommon.main.case_style:main',
        ],
    },
)
