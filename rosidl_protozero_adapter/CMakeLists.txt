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
set(_options_proto "${proto_dir}/rosidl_protozero/options.proto")
set(_options_python_dir "${CMAKE_CURRENT_BINARY_DIR}/python")
set(_options_python_file "${_options_python_dir}/rosidl_protozero/options_pb2.py")
set(_options_descriptor_dir "${CMAKE_CURRENT_BINARY_DIR}/options_pb/rosidl_protozero")
set(_options_descriptor "${_options_descriptor_dir}/options.pb")
set(_options_protoc_include_args "-I${proto_dir}")
foreach (_include_dir ${Protobuf_INCLUDE_DIRS})
    list(APPEND _options_protoc_include_args "-I${_include_dir}")
endforeach ()

add_custom_command(
        OUTPUT "${_options_python_file}" "${_options_descriptor}"
        COMMAND
        "${CMAKE_COMMAND}" -E make_directory
        "${_options_python_dir}" "${_options_descriptor_dir}"
        COMMAND
        "${Protobuf_PROTOC_EXECUTABLE}"
        ${_options_protoc_include_args}
        "--python_out=${_options_python_dir}"
        "--include_imports"
        "--descriptor_set_out=${_options_descriptor}"
        "${_options_proto}"
        DEPENDS "${_options_proto}" "${Protobuf_PROTOC_EXECUTABLE}"
        COMMENT "Generating options Protobuf Python bindings and descriptor set"
)
add_custom_target(
        "${PROJECT_NAME}__proto" ALL
        DEPENDS "${_options_python_file}" "${_options_descriptor}"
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
        FILES "${_options_python_file}"
        DESTINATION "${PYTHON_INSTALL_DIR}/rosidl_protozero"
)

install(
        FILES "${_options_descriptor}"
        DESTINATION "share/${PROJECT_NAME}/proto/rosidl_protozero"
)

install(
        PROGRAMS "${CMAKE_CURRENT_SOURCE_DIR}/bin/${PROJECT_NAME}"
        DESTINATION "lib/${PROJECT_NAME}"
)
