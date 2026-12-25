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
@# Template source: rosidl_protozero_adapter/resource/struct.idl.em
@
@#######################################################################
@# EmPy template for the struct definition inside a generated .idl file
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate the struct for
@#  - naming_convention (IdlNamingConvention): file and identifier names
@#  - idl_struct_name (string, optional): override the generated IDL struct name
@#  - proto_types (dict): generated ROS package, namespace and struct for
@#    each protobuf type name
@#######################################################################
@
@{
import itertools

from google.protobuf.descriptor_pb2 import DescriptorProto, EnumDescriptorProto, FieldDescriptorProto

from rosidl_protozero_pycommon.utils import escape

from rosidl_protozero_adapter import deduce_idl_type
from rosidl_protozero_adapter.utils import \
    is_oneof_member, \
    is_synthetic_oneof

from rosidl_protozero.options_pb2 import rosidl_field

struct_name = idl_struct_name if 'idl_struct_name' in locals() else naming_convention.struct(pkg_and_msg_name)
}@
struct @(struct_name) {
@[if isinstance(message, DescriptorProto)]@
@[  if message.field]@
@{
flag_fields = []
for field in itertools.chain(message.oneof_decl, message.field):
    if field.name in field_flag_by_name[pkg_and_msg_name]:
        flag_fields.append(field)
}@
@[      for field in flag_fields]@
    boolean @(naming_convention.field_flag(pkg_and_msg_name, field.name));
@[      end for]@
@[      for curr_oneof_idx, oneof_field in filter(
        lambda pair, pred=is_synthetic_oneof, msg=message: not pred(msg, pair[0]),
        enumerate(message.oneof_decl),
      )]@
    @(deduce_idl_type(oneof_field, proto_types)) @(naming_convention.field(message.name, oneof_field.name));
@[          for field in filter(lambda m, idx=curr_oneof_idx: m.HasField('oneof_index') and idx == m.oneof_index, message.field)]@
@TEMPLATE(
    'struct__field.idl.em',
    field=field,
    message=message,
)
@[          end for]@
@[      end for]@
@[      for field in filter(
        lambda m, pred=is_oneof_member, msg=message: not pred(m, msg),
        message.field,
      )]@
@{          field_idl_type = deduce_idl_type(field, proto_types) }@
@TEMPLATE(
    'struct__field.idl.em',
    field=field,
    message=message,
)
@[      end for]@
@[  else]@
    uint8 structure_needs_at_least_one_member;
@[  end if]@
@[elif isinstance(message, EnumDescriptorProto)]@
@{  enum_idl_type = deduce_idl_type(message, proto_types) }@
    @(enum_idl_type) @(naming_convention.enum_field(message.name));
@[else]@
@{  raise RuntimeError(f"Message '{message.name}' is not supported") }@
@[end if]@
};@
