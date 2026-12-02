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
// generated from rosidl_protozero_generator_cpp/resource/msg__clear.hpp.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/pbf/detail/<name>__clear.hpp files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate clear() for
@#  - naming_convention (CppNamingConvention): file and identifier names
@#  - proto_types (dict): generated C++ package, namespace and struct for
@#    each protobuf type name
@#  - all_messages (dict): every message in the generation closure
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import DescriptorProto, EnumDescriptorProto, FieldDescriptorProto

from rosidl_protozero_adapter.utils import \
    is_oneof_member, \
    is_synthetic_oneof

from rosidl_protozero_generator_cpp import deduce_cpp_type_name

header_guard = naming_convention.header_guard(package_name, 'protozero', 'detail', *pkg_and_msg_name, 'clear')

namespace = naming_convention.namespace()
struct_name = naming_convention.struct(pkg_and_msg_name)
}@
#ifndef @(header_guard)
#define @(header_guard)

#include <@(package_name)/@(naming_convention.struct_definition_header_path(pkg_and_msg_name))>
@[if isinstance(message, DescriptorProto)]@
@[  for field in message.field]@
@[    if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{      field_cpp_package, field_type_name = deduce_cpp_type_name(field, proto_types) }@
#include <@(field_cpp_package)/@(naming_convention.struct_clear_header_path(field_type_name))>
@[    end if]@
@[  end for]@
@[end if]@

namespace @(package_name)::@(namespace) {

    /// Clears the state a decode() would otherwise merge into: presence flags,
    /// repeated fields and oneof discriminators, which go back to zero. A
    /// message-valued oneof member is replaced by a default-constructed value;
    /// other scalar values stay as they are. An enum wrapper goes back to its
    /// default value.
    template<typename AllocatorT>
    void clear(@(package_name)::msg::@(struct_name)_<AllocatorT> &dst) noexcept {
@[if isinstance(message, DescriptorProto)]@
@{
flag_fields = []
repeated_fields = []
oneof_messages = []
has_real_oneof = False

for oneof in message.oneof_decl:
    if oneof.name in field_flag_by_name[pkg_and_msg_name]:
        flag_fields.append(oneof)

for field in message.field:
    if field.name in field_flag_by_name[pkg_and_msg_name]:
        flag_fields.append(field)
    if field.HasField('label') and field.label == FieldDescriptorProto.Label.LABEL_REPEATED:
        repeated_fields.append(field)
    if is_oneof_member(field, message) and field.type == FieldDescriptorProto.Type.TYPE_MESSAGE:
        oneof_messages.append(field)

for index in range(len(message.oneof_decl)):
    if not is_synthetic_oneof(message, index):
        has_real_oneof = True
}@
@[  if not (flag_fields or repeated_fields or oneof_messages or has_real_oneof)]@
        (void) dst;
@[  end if]@
@[  for field in flag_fields]@
        dst.@(naming_convention.field_flag(pkg_and_msg_name, field.name)) = false;
@[  end for]@
@[  for field in repeated_fields]@
        dst.@(naming_convention.field(pkg_and_msg_name, field.name)).clear();
@[  end for]@
@[  for index, oneof in enumerate(message.oneof_decl)]@
@[    if not is_synthetic_oneof(message, index)]@
        dst.@(naming_convention.field(pkg_and_msg_name, oneof.name)) = 0;
@[    end if]@
@[  end for]@
@[  for field in oneof_messages]@
        dst.@(naming_convention.field(pkg_and_msg_name, field.name)) =
            decltype(dst.@(naming_convention.field(pkg_and_msg_name, field.name))){};
@[  end for]@
@[elif isinstance(message, EnumDescriptorProto)]@
        dst.value = 0;
@[else]@
@{  raise RuntimeError(f"Unsupported message type: '{message}'") }@
@[end if]@
    }

} // namespace @(package_name)::@(namespace)

#endif // @(header_guard)
