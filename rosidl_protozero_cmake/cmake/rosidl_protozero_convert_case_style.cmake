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

function(rosidl_protozero_convert_case_style out_var)
    find_program(ros2_EXECUTABLE "ros2" REQUIRED)

    cmake_parse_arguments(
            ARG
            "" "CASE" ""
            ${ARGN}
    )

    if (NOT ARG_CASE)
        message(FATAL_ERROR "rosidl_protozero_convert_case_style(): no case style specified")
    endif ()

    execute_process(
            COMMAND
            "${ros2_EXECUTABLE}" run
            rosidl_protozero_pycommon case_style
            --case "${ARG_CASE}"
            "${ARG_UNPARSED_ARGUMENTS}"
            OUTPUT_VARIABLE output
            ERROR_VARIABLE error
            RESULT_VARIABLE result
    )

    if (NOT result EQUAL 0)
        message(FATAL_ERROR "Process return code ${result}:\n${error}")
    endif ()

    set(${out_var} ${output} PARENT_SCOPE)
endfunction()
