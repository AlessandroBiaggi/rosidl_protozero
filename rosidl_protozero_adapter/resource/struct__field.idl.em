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
@# Template source: rosidl_protozero_adapter/resource/struct__field.idl.em
@
@#######################################################################
@# EmPy template for one field line inside a generated .idl struct
@#
@# Context:
@#  - field (FieldDescriptorProto): the field to declare
@#  - message (DescriptorProto): the message the field belongs to
@#  - naming_convention (IdlNamingConvention): file and identifier names
@#  - proto_types (dict): generated ROS package, namespace and struct for
@#    each protobuf type name
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import FieldDescriptorProto

from rosidl_protozero.options_pb2 import \
    RosidlSequenceSize, \
    rosidl_field

from rosidl_protozero_adapter import deduce_idl_type

field_idl_type = deduce_idl_type(field, proto_types)
field_idl_name = naming_convention.field(message.name, field.name)
}@
@[if not field.HasField('label') or field.label != FieldDescriptorProto.Label.LABEL_REPEATED]@
    @(field_idl_type) @(field_idl_name);
@[elif not field.options.HasExtension(rosidl_field)]@
    sequence<@(field_idl_type)> @(field_idl_name);
@[else]@
@{  field_opts = field.options.Extensions[rosidl_field] }@
@[  if field_opts.sequence_size == RosidlSequenceSize.ROSIDL_SEQUENCE_DYNAMIC_SIZE]@
    sequence<@(field_idl_type)> @(field_idl_name);
@[  elif field_opts.sequence_size == RosidlSequenceSize.ROSIDL_SEQUENCE_FIXED_SIZE]@
@{
assert field_opts.HasField('sequence_capacity') and field_opts.sequence_capacity > 0, \
    f"Repeated field with fixed size '{field.name}' " \
    f"in message '{message.name}' must have a sequence capacity greater than zero"
}@
    @(field_idl_type) @(field_idl_name)[@(field_opts.sequence_capacity)];
@[  elif field_opts.sequence_size == RosidlSequenceSize.ROSIDL_SEQUENCE_BOUNDED_SIZE]@
@{
assert field_opts.HasField('sequence_capacity') and field_opts.sequence_capacity > 0, \
    f"Repeated field with bounded size '{field.name}' " \
    f"in message '{message.name}' must have a sequence capacity greater that zero"
}@
    sequence<@(field_idl_type), @(field_opts.sequence_capacity)> @(field_idl_name);
@[  else]@
@{      raise RuntimeError(f"Field '{field.name}' in message '{message.name}' has invalid sequence size") }@
@[  end if]@
@[end if]@
