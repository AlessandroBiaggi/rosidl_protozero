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

#
# Escape a string for a JSON string literal, quotes included.
#
function(_rosidl_protozero_json_escape output value)
    set(escaped "${value}")
    string(REPLACE "\\" "\\\\" escaped "${escaped}")
    string(REPLACE "\"" "\\\"" escaped "${escaped}")
    string(REPLACE "\n" "\\n" escaped "${escaped}")
    string(REPLACE "\r" "\\r" escaped "${escaped}")
    string(REPLACE "\t" "\\t" escaped "${escaped}")
    set(${output} "\"${escaped}\"" PARENT_SCOPE)
endfunction()

#
# Generate a JSON file containing the rosidl protozero generator arguments.
#
#
# @public
#
function(rosidl_protozero_write_generator_arguments output_file)
    set(FLAG_KEYWORDS
            ""
    )

    set(REQUIRED_ONE_VALUE_KEYWORDS
            "PACKAGE_NAME"
    )
    set(OPTIONAL_ONE_VALUE_KEYWORDS
            "OUTPUT_DIR"
            "TEMPLATE_DIR"
            "OPTIONS_DESCRIPTOR"
    )

    set(REQUIRED_MULTI_VALUE_KEYWORDS
            "INTERFACE_TUPLES"
    )
    set(OPTIONAL_MULTI_VALUE_KEYWORDS
            "INCLUDE_DIR_TUPLES"
            "MESSAGE_TUPLES"
            "DEPENDENCY_TUPLES"
            "PROTOBUF_INCLUDE_DIRS"
            "DEPENDENCY_PB2_MODULES"
    )

    cmake_parse_arguments(
            ARG "${FLAG_KEYWORDS}"
            "${REQUIRED_ONE_VALUE_KEYWORDS};${OPTIONAL_ONE_VALUE_KEYWORDS}"
            "${REQUIRED_MULTI_VALUE_KEYWORDS};${OPTIONAL_MULTI_VALUE_KEYWORDS}"
            ${ARGN}
    )

    if (ARG_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR
                "rosidl_protozero_write_generator_arguments() called "
                "with unused arguments: ${ARG_UNPARSED_ARGUMENTS}"
        )
    endif ()

    foreach (required_argument ${REQUIRED_ONE_VALUE_KEYWORDS})
        if (NOT ARG_${required_argument})
            message(FATAL_ERROR
                    "rosidl_protozero_write_generator_arguments() must "
                    "be invoked with the ${required_argument} argument"
            )
        endif ()
    endforeach ()

    foreach (required_argument ${REQUIRED_MULTI_VALUE_KEYWORDS})
        if (NOT ARG_${required_argument})
            message(FATAL_ERROR
                    "rosidl_protozero_write_generator_arguments() must "
                    "be invoked with the ${required_argument} argument"
            )
        endif ()
    endforeach ()

    set(arguments "{")
    set(has_member FALSE)

    foreach (flag_argument ${FLAG_KEYWORDS})
        string(TOLOWER "${flag_argument}" key)

        if (ARG_${flag_argument})
            set(flag_value "true")
        else ()
            set(flag_value "false")
        endif ()

        if (has_member)
            string(APPEND arguments ", ")
        endif ()
        set(has_member TRUE)
        string(APPEND arguments "\"${key}\": ${flag_value}")
    endforeach ()

    foreach (one_value_argument ${REQUIRED_ONE_VALUE_KEYWORDS} ${OPTIONAL_ONE_VALUE_KEYWORDS})
        if (ARG_${one_value_argument})
            string(TOLOWER "${one_value_argument}" key)
            _rosidl_protozero_json_escape(value "${ARG_${one_value_argument}}")

            if (has_member)
                string(APPEND arguments ", ")
            endif ()
            set(has_member TRUE)
            string(APPEND arguments "\"${key}\": ${value}")
        endif ()
    endforeach ()

    foreach (multi_value_argument ${REQUIRED_MULTI_VALUE_KEYWORDS} ${OPTIONAL_MULTI_VALUE_KEYWORDS})
        if (ARG_${multi_value_argument})
            string(TOLOWER "${multi_value_argument}" key)

            if (has_member)
                string(APPEND arguments ", ")
            endif ()
            set(has_member TRUE)
            string(APPEND arguments "\"${key}\": [")

            set(array_has_member FALSE)
            foreach (value IN LISTS ARG_${multi_value_argument})
                _rosidl_protozero_json_escape(escaped "${value}")

                if (array_has_member)
                    string(APPEND arguments ", ")
                endif ()
                set(array_has_member TRUE)
                string(APPEND arguments "${escaped}")
            endforeach ()

            string(APPEND arguments "]")
        endif ()
    endforeach ()

    string(APPEND arguments "}")

    get_filename_component(output_path "${output_file}" PATH)
    file(MAKE_DIRECTORY "${output_path}")
    file(WRITE "${output_file}" "${arguments}")
endfunction()
