# Copyright 2026 Alessandro Biaggi
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

macro(_rosidl_protozero_cmake_register_package_hook)
    if (NOT DEFINED _ROSIDL_PROTOZERO_CMAKE_PACKAGE_HOOK_REGISTERED)
        set(_ROSIDL_PROTOZERO_CMAKE_PACKAGE_HOOK_REGISTERED TRUE)

        find_package(ament_cmake_core QUIET REQUIRED)
        ament_register_extension("ament_package" "rosidl_protozero_cmake"
                "rosidl_protozero_cmake_package_hook.cmake")

        find_package(ament_cmake_export_dependencies QUIET REQUIRED)
    endif ()
endmacro()

find_package(ament_cmake QUIET REQUIRED)
find_package(ament_cmake_python QUIET REQUIRED)
find_package(rosidl_cmake QUIET REQUIRED)
find_package(rosidl_protozero_adapter QUIET REQUIRED)
find_package(rosidl_protozero_pycommon QUIET REQUIRED)

find_package(std_msgs QUIET REQUIRED)
find_package(Protobuf QUIET REQUIRED COMPONENTS protoc)

ament_register_extension(
        "ament_package"
        "rosidl_protozero_cmake"
        "rosidl_protozero_cmake_package_hook.cmake"
)

include("${rosidl_protozero_cmake_DIR}/rosidl_protozero_convert_case_style.cmake")
include("${rosidl_protozero_cmake_DIR}/rosidl_protozero_write_generator_arguments.cmake")
include("${rosidl_protozero_cmake_DIR}/rosidl_protozero_generate_interfaces.cmake")
