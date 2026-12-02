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

"""Predicates over protobuf field descriptors used by the templates."""

from google.protobuf.descriptor_pb2 import FieldDescriptorProto

from rosidl_protozero.options_pb2 import RosidlSequenceSize, rosidl_field


def is_repeated(
        field: FieldDescriptorProto,
        FD=FieldDescriptorProto,
) -> bool:
    """Whether the field is a repeated (sequence) field."""
    return field.HasField('label') and field.label == FD.Label.LABEL_REPEATED


def is_required(
        field: FieldDescriptorProto,
        FD=FieldDescriptorProto,
) -> bool:
    """Whether the field is a proto2 required field."""
    return field.HasField('label') and field.label == FD.Label.LABEL_REQUIRED


def is_fixed_sequence(field: FieldDescriptorProto) -> bool:
    """Whether a repeated field has a fixed-size ROS sequence option."""
    return (
        is_repeated(field) and
        field.options.HasExtension(rosidl_field) and
        field.options.Extensions[rosidl_field].sequence_size ==
        RosidlSequenceSize.ROSIDL_SEQUENCE_FIXED_SIZE
    )


def is_packable(
        field: FieldDescriptorProto,
        FD=FieldDescriptorProto,
) -> bool:
    """Whether protobuf allows the packed encoding for the field.

    Only repeated primitive numeric fields, including ``bool`` and enums, are
    packable. Strings, bytes and messages are always length-delimited.
    """
    return (
        is_repeated(field, FD) and
        field.type not in (
            FD.Type.TYPE_MESSAGE,
            FD.Type.TYPE_BYTES,
            FD.Type.TYPE_STRING,
        ))
