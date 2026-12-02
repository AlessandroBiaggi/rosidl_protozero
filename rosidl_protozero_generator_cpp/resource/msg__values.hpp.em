@# Copyright 2026 Alessandro Biaggi
@#
@# Licensed under the Apache License, Version 2.0 (the "License");
@# you may not use this file except in compliance with the License.
@# You may obtain a copy of the License at
@#
@#     http://www.apache.org/licenses/LICENSE-2.0
@#
@# Unless required by applicable law or agreed to in writing, software
@# distributed under the License is distributed on an "AS IS" BASIS,
@# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
@# See the License for the specific language governing permissions and
@# limitations under the License.
@
// generated from rosidl_protozero_generator_cpp/resource/msg__values.hpp.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/pbf/detail/<name>__values.hpp files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the enum
@#  - message (EnumDescriptorProto): the descriptor to generate values for
@#  - naming_convention (CppNamingConvention): file and identifier names
@#  - proto_types (dict): generated C++ package, namespace and struct for
@#    each protobuf type name
@#  - all_messages (dict): every message in the generation closure
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import EnumDescriptorProto

from rosidl_protozero_generator_cpp import deduce_cpp_type

header_guard = naming_convention.header_guard(package_name, 'protozero', 'detail', *pkg_and_msg_name, 'values')

namespace = naming_convention.namespace()
struct_name = naming_convention.struct(pkg_and_msg_name)
}@
#ifndef @(header_guard)
#define @(header_guard)

#include <cstdint>

#include <@(package_name)/@(naming_convention.struct_header_path(pkg_and_msg_name))>
#include <@(package_name)/@(naming_convention.visibility_control_header_path())>

namespace @(package_name)::@(namespace) {

@[if not isinstance(message, EnumDescriptorProto)]@
@{  raise RuntimeError(f"Unsupported message type '{message}'") }@
@[end if]@
@{  _, _, _, field_pbf_type, _, _, _, _ = deduce_cpp_type(message, proto_types) }@
    // The values the proto declares, as an enum the generated code can switch
    // over. They cannot be tag enumerators: a tag is an unsigned field number,
    // while a value can be negative.
    enum class @(naming_convention.visibility_control_public()) @(struct_name) : @(field_pbf_type) {
@[  for value in message.value]@
@{      value_name = naming_convention.enum_value(pkg_and_msg_name, value.name) }@
        @(value_name) = @(package_name)::msg::@(struct_name)::@(value_name),
@[  end for]@
    };

} // namespace @(package_name)::@(namespace)

#endif // @(header_guard)
