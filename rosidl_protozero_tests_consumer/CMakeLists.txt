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
project(rosidl_protozero_tests_consumer)

find_package(ament_cmake REQUIRED)
find_package(rosidl_protozero_runtime REQUIRED)
find_package(rosidl_protozero_tests_dep REQUIRED)
find_package(rosidl_protozero_tests REQUIRED)

# The installed targets point at the install prefix, so this package sees the
# same headers and libraries a downstream package would.
add_executable(consumer src/consumer.cpp)
ament_target_dependencies(consumer rosidl_protozero_tests)

install(
        TARGETS consumer
        DESTINATION "lib/${PROJECT_NAME}"
)

if (BUILD_TESTING)
    enable_testing()

    # The installed interface package publishes its generator target as a
    # variable, so a downstream package can reach it without the build tree.
    if (NOT rosidl_protozero_tests_TARGETS__rosidl_protozero_generator_cpp)
        message(FATAL_ERROR
                "rosidl_protozero_tests did not export rosidl_protozero_generator_cpp")
    endif ()

    add_test(NAME consumer COMMAND consumer)
endif ()

ament_package()
