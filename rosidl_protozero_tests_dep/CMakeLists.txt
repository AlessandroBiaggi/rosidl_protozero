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

cmake_minimum_required(VERSION 3.8)
project(rosidl_protozero_tests_dep)

find_package(ament_cmake REQUIRED)

# Test fixture: the interfaces rosidl_protozero_tests imports. Only DepItem is
# requested, so DepInner and DepMode must still be generated through the
# reference closure and Unrelated must not be generated at all.
if (BUILD_TESTING)
    find_package(rosidl_protozero_default_generators REQUIRED)

    rosidl_protozero_generate_interfaces(${PROJECT_NAME}
            "proto/base_dep.proto"
            INCLUDE_DIR_TUPLES "proto"
            MESSAGE_TUPLES "DepItem"
    )
endif ()

ament_package()
