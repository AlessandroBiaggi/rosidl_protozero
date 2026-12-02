#!/usr/bin/env bash
# Builds the workspace inside the CI image and runs the tests the matrix covers.
set -euo pipefail

# ROS setup scripts read unset variables.
set +u
source "/opt/ros/${ROS_DISTRO}/setup.bash"
set -u

cd /ws

echo "::group::Toolchain"
echo "ROS_DISTRO=${ROS_DISTRO}"
protoc --version
python3 -c 'import google.protobuf; print("python protobuf", google.protobuf.__version__)'
echo "::endgroup::"

colcon build --base-paths src/rosidl_protozero

set +u
source install/setup.bash
set -u

echo "::group::Unit, code generation, wire and interop tests"
python3 -m pytest src/rosidl_protozero/rosidl_protozero_pycommon/test
colcon test \
  --packages-skip rosidl_protozero_pycommon \
  --event-handlers console_cohesion+ \
  --return-code-on-test-failure
colcon test-result --all --verbose
echo "::endgroup::"
