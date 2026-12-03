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
project(rosidl_protozero_tests)

find_package(ament_cmake REQUIRED)

# Everything this package produces is test material: the interfaces, the
# interop tool and the tests themselves only exist to exercise the generators.
if (BUILD_TESTING)
    find_package(rosidl_protozero_default_generators REQUIRED)
    find_package(rosidl_protozero_tests_dep REQUIRED)
    find_package(ament_cmake_gtest REQUIRED)
    find_package(ament_cmake_pytest REQUIRED)

    rosidl_protozero_generate_interfaces(${PROJECT_NAME}
            "proto/any.proto"
            "proto/base.proto"
            "proto/collections.proto"
            "proto/legacy.proto"
            "proto/maps.proto"
            "proto/options.proto"
            "proto/packaged.proto"
            "proto/presence.proto"
            "proto/services.proto"
            "proto/uses_dep.proto"
            INCLUDE_DIR_TUPLES "proto"
            DEPENDENCIES rosidl_protozero_tests_dep
    )

    # Same-package targets: the ROS typesupport and the pbf generator, whose
    # target carries the generated pbf headers as build outputs.
    rosidl_get_typesupport_target(cpp_typesupport_target ${PROJECT_NAME} rosidl_typesupport_cpp)
    rosidl_get_typesupport_target(pbf_typesupport_target ${PROJECT_NAME} rosidl_protozero_generator_cpp)

    add_executable(interop_tool test/interop_tool.cpp)
    ament_target_dependencies(interop_tool rosidl_protozero_runtime)
    target_link_libraries(interop_tool
            "${cpp_typesupport_target}"
            "${pbf_typesupport_target}"
    )
    install(
            TARGETS interop_tool
            DESTINATION "lib/${PROJECT_NAME}"
    )

    ament_add_gtest(test_codegen test/test_codegen.cpp)
    ament_target_dependencies(test_codegen rosidl_protozero_runtime)
    target_link_libraries(test_codegen
            "${cpp_typesupport_target}"
            "${pbf_typesupport_target}"
    )

    # Round-trips a message embedding a type imported from the dependency package.
    ament_add_gtest(test_import test/test_import.cpp)
    ament_target_dependencies(test_import rosidl_protozero_runtime)
    target_link_libraries(test_import
            "${cpp_typesupport_target}"
            "${pbf_typesupport_target}"
    )

    ament_add_pytest_test(test_interop test/test_interop.py TIMEOUT 120)
    ament_add_pytest_test(test_filtering test/test_filtering.py TIMEOUT 120)
    ament_add_pytest_test(test_cmake_arguments test/test_cmake_arguments.py TIMEOUT 60)
    ament_add_pytest_test(test_pb_only test/test_pb_only.py TIMEOUT 60)
endif ()

ament_package()
