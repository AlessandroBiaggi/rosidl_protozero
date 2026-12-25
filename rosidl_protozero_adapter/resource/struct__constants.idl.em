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
@# Template source: rosidl_protozero_adapter/resource/struct__constants.idl.em
@
@#######################################################################
@# EmPy template for the oneof constants module inside a generated .idl file
@#
@# Context:
@#  - message (DescriptorProto): the message whose oneofs are declared
@#  - struct_name (string): name of the generated constants module
@#  - naming_convention (IdlNamingConvention): file and identifier names
@#  - proto_types (dict): generated ROS package, namespace and struct for
@#    each protobuf type name
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import \
    DescriptorProto, \
    EnumDescriptorProto

from rosidl_protozero_adapter import deduce_idl_type
from rosidl_protozero_adapter.utils import is_synthetic_oneof
}@
@[if isinstance(message, DescriptorProto) and message.field]@
module @(struct_name)_Constants {
@[  for oneof_index, oneof_field in filter(
        lambda pair, pred=is_synthetic_oneof, msg=message: not pred(msg, pair[0]),
        enumerate(message.oneof_decl),
      )]@
@{      oneof_idl_type = deduce_idl_type(oneof_field, proto_types) }@
@[      for field in filter(lambda m, idx=oneof_index: m.HasField('oneof_index') and m.oneof_index == idx, message.field)]@
    const @(oneof_idl_type) @(naming_convention.oneof_value(message.name, oneof_field.name, field.name)) = @(field.number);
@[      end for]@

@[  end for]@
@[  for field in message.field]@
    const uint32 @(naming_convention.field_number(message.name, field.name)) = @(field.number);
@[  end for]@
};
@[elif isinstance(message, EnumDescriptorProto)]@
module @(struct_name)_Constants {
@{  enum_idl_type = deduce_idl_type(message, proto_types) }@
@[  for value in message.value]@
    const @(enum_idl_type) @(naming_convention.enum_value(message.name, value.name)) = @(value.number);
@[  end for]@
};
@[end if]@
