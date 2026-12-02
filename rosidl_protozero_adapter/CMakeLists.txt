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
project(rosidl_protozero_adapter)

if (CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    add_compile_options(-Wall -Wextra -Wpedantic)
endif ()

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(Protobuf REQUIRED)

set(proto_dir "${CMAKE_CURRENT_SOURCE_DIR}/proto")
file(GLOB_RECURSE proto_files "${proto_dir}/*.proto")
add_library(
        "${PROJECT_NAME}__proto"
        OBJECT "${proto_files}"
)
ament_target_dependencies("${PROJECT_NAME}__proto" "Protobuf")
protobuf_generate(
        TARGET "${PROJECT_NAME}__proto"
        LANGUAGE python
        IMPORT_DIRS "${proto_dir}"
        PROTOC_OUT_DIR "${CMAKE_CURRENT_BINARY_DIR}"
)

ament_python_install_package("${PROJECT_NAME}")

if (BUILD_TESTING)
    find_package(ament_cmake_pytest REQUIRED)
    ament_add_pytest_test(pytest test)
endif ()

ament_package(
        CONFIG_EXTRAS "rosidl_protozero_adapter-extras.cmake.in"
)

install(
        DIRECTORY
        "${CMAKE_CURRENT_SOURCE_DIR}/cmake"
        "${CMAKE_CURRENT_SOURCE_DIR}/resource"
        "${CMAKE_CURRENT_SOURCE_DIR}/proto"
        DESTINATION "share/${PROJECT_NAME}"
)

install(
        DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/proto/rosidl_protozero"
        DESTINATION "${PYTHON_INSTALL_DIR}"
)

install(
        PROGRAMS "${CMAKE_CURRENT_SOURCE_DIR}/bin/${PROJECT_NAME}"
        DESTINATION "lib/${PROJECT_NAME}"
)
