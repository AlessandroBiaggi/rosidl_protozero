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

# Included from rosidl_protozero_default_generators/rosidl_protozero_default_generators-extras.cmake

find_package(ament_cmake_core REQUIRED)
ament_index_get_resources(
        rosidl_protozero_generator_packages "rosidl_protozero_generator_packages")

# The ROS generators turn the generated .idl into messages, the protozero
# packages add the CMake glue, the code generator and the runtime headers.
set(_exported_dependencies
        "rosidl_default_generators"
        "rosidl_protozero_cmake"
        "rosidl_protozero_runtime"
        ${rosidl_protozero_generator_packages}
)
list(REMOVE_DUPLICATES _exported_dependencies)

# find_package() all dependencies and aggregate their DEFINITIONS,
# INCLUDE_DIRS and LIBRARIES like rosidl_default_generators does.
foreach (_dep ${_exported_dependencies})
    find_package("${_dep}" REQUIRED)

    if (${_dep}_DEFINITIONS)
        list(APPEND rosidl_protozero_default_generators_DEFINITIONS "${${_dep}_DEFINITIONS}")
    endif ()
    if (${_dep}_INCLUDE_DIRS)
        list(APPEND rosidl_protozero_default_generators_INCLUDE_DIRS "${${_dep}_INCLUDE_DIRS}")
    endif ()
    if (${_dep}_LIBRARIES)
        list(APPEND rosidl_protozero_default_generators_LIBRARIES "${${_dep}_LIBRARIES}")
    endif ()
endforeach ()
