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
project(rosidl_protozero_pycommon)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package("${PROJECT_NAME}")

if (BUILD_TESTING)
    find_package(ament_cmake_pytest REQUIRED)
    # Run every test from the package directory, not from the build directory.
    file(GLOB _rosidl_protozero_pycommon_test_files "${CMAKE_CURRENT_SOURCE_DIR}/test/test_*.py")
    foreach (_test_file IN LISTS _rosidl_protozero_pycommon_test_files)
        get_filename_component(_test_name "${_test_file}" NAME_WE)
        ament_add_pytest_test(
                "${_test_name}" "${_test_file}"
                WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        )
    endforeach ()
    unset(_rosidl_protozero_pycommon_test_files)
endif ()

ament_package(
        CONFIG_EXTRAS "${PROJECT_NAME}-extras.cmake.in"
)

install(
        PROGRAMS "${CMAKE_CURRENT_SOURCE_DIR}/bin/case_style"
        DESTINATION "lib/${PROJECT_NAME}"
)
