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
project(rosidl_protozero_runtime)

if(NOT CMAKE_C_STANDARD)
    set(CMAKE_C_STANDARD 99)
endif()
if (NOT CMAKE_CXX_STANDARD)
    set(CMAKE_CXX_STANDARD 17)
endif ()

if (CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    add_compile_options(-Wall -Wextra -Wpedantic)
endif ()

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(builtin_interfaces REQUIRED)
find_package(std_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
        "msg/Any.msg"
        "msg/Bytes.msg"
)

add_library("rosidl_protozero" INTERFACE)
set_target_properties("rosidl_protozero" PROPERTIES LINKER_LANGUAGE CXX)
target_include_directories("rosidl_protozero" INTERFACE
        # protozero
        "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/protozero/include>"
        "$<INSTALL_INTERFACE:include/${PROJECT_NAME}>"
        # rosidl
        "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>"
        "$<INSTALL_INTERFACE:include/${PROJECT_NAME}>"
)
ament_target_dependencies("rosidl_protozero" INTERFACE
        "builtin_interfaces"
        "std_msgs"
)

install(
        DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/protozero/include/"
        DESTINATION "include/${PROJECT_NAME}"
)
install(
        DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/include/"
        DESTINATION "include/${PROJECT_NAME}"
)

install(
        TARGETS "rosidl_protozero"
        EXPORT "export_${PROJECT_NAME}"
        LIBRARY DESTINATION lib
        ARCHIVE DESTINATION lib
        RUNTIME DESTINATION bin
)

ament_export_dependencies(
        "builtin_interfaces"
        "rosidl_default_runtime"
        "std_msgs"
)
ament_export_targets("export_${PROJECT_NAME}" HAS_LIBRARY_TARGET)

ament_package()
