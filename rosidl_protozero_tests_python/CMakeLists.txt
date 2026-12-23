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
project(rosidl_protozero_tests_python)

find_package(ament_cmake REQUIRED)

if (BUILD_TESTING)
    find_package(rosidl_protozero_default_generators REQUIRED)
    find_package(Protobuf REQUIRED COMPONENTS protoc)
    find_package(ament_cmake_pytest REQUIRED)

    set(_prebuilt_pb "${CMAKE_CURRENT_BINARY_DIR}/optin_prebuilt.pb")
    execute_process(
            COMMAND
            "${Protobuf_PROTOC_EXECUTABLE}"
            "-I${CMAKE_CURRENT_SOURCE_DIR}/proto"
            "--include_imports"
            "--descriptor_set_out=${_prebuilt_pb}"
            "${CMAKE_CURRENT_SOURCE_DIR}/proto/optin_prebuilt.proto"
            RESULT_VARIABLE _protoc_result
            ERROR_VARIABLE _protoc_error
    )
    if (NOT _protoc_result EQUAL 0)
        message(FATAL_ERROR "protoc failed: ${_protoc_error}")
    endif ()

    rosidl_protozero_generate_interfaces(${PROJECT_NAME}
            GENERATE_PYTHON
            "proto/direct.proto"
            "${CMAKE_CURRENT_BINARY_DIR}:optin_prebuilt.pb"
            INCLUDE_DIR_TUPLES "proto"
    )

    ament_add_pytest_test(test_python_bindings test/test_python_bindings.py TIMEOUT 60)
endif ()

ament_package()
