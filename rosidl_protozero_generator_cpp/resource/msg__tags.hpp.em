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
// generated from rosidl_protozero_generator_cpp/resource/msg__tags.hpp.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/pbf/detail/<name>__tags.hpp files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message
@#  - message (DescriptorProto): the descriptor to generate tags for
@#  - naming_convention (CppNamingConvention): file and identifier names
@#  - proto_types (dict): generated C++ package, namespace and struct for
@#    each protobuf type name
@#  - all_messages (dict): every message in the generation closure
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import DescriptorProto

header_guard = naming_convention.header_guard(package_name, 'protozero', 'detail', *pkg_and_msg_name, 'tags')

namespace = naming_convention.namespace()
struct_name = naming_convention.struct(pkg_and_msg_name)
decode_decl_name = naming_convention.decode_decl()
}@
#ifndef @(header_guard)
#define @(header_guard)

#include <memory>
#include <string_view>

#include <protozero/types.hpp>

#include <@(package_name)/@(naming_convention.struct_header_path(pkg_and_msg_name))>
#include <@(package_name)/@(naming_convention.visibility_control_header_path())>

namespace @(package_name)::@(namespace) {

@[if isinstance(message, DescriptorProto)]@
    // The attribute has to follow the 'enum class' keyword, otherwise GCC
    // reports it as ignored in the declaration of the enum.
    enum class @(naming_convention.visibility_control_public()) @(struct_name) : protozero::pbf_tag_type {
@[  for field in message.field]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
@{      field_number = naming_convention.field_number(pkg_and_msg_name, field.name) }@
        @(field_name) = @(package_name)::msg::@(struct_name)::@(field_number),
@[  end for]@
    };

    /// The proto field name of `field`, for diagnostics. Empty when the number is
    /// not a field of this message.
    inline std::string_view field_name(@(struct_name) field) noexcept {
        switch (field) {
@[  for field in message.field]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
            case @(struct_name)::@(field_name):
                return "@(field.name)";
@[  end for]@
            default:
                return "";
        }
    }
@[else]@
@{  raise RuntimeError(f"Unsupported message type '{message}'")}@
@[end if]@

} // namespace @(package_name)::@(namespace)

#endif // @(header_guard)
