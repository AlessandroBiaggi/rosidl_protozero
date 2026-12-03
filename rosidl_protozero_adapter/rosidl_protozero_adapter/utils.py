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

from google.protobuf.descriptor_pb2 import DescriptorProto, FieldDescriptorProto, OneofDescriptorProto

from rosidl_protozero.options_pb2 import rosidl_field, rosidl_oneof

# Well-known types that have an existing ROS message with the same wire
# layout, so no interface has to be generated for them.
PROTOBUF_WELL_KNOWN_TYPES_TO_IDL = {
    ('google', 'protobuf', 'Any'):
        ('rosidl_protozero_runtime', 'msg', 'Any'),
    ('google', 'protobuf', 'Timestamp'):
        ('builtin_interfaces', 'msg', 'Time'),
    ('google', 'protobuf', 'Duration'):
        ('builtin_interfaces', 'msg', 'Duration'),
    ('google', 'protobuf', 'Empty'):
        ('std_msgs', 'msg', 'Empty'),
}

# The pbf side of the mapping above. Protobuf wire format, not ROS, defines
# these messages, so their encode/decode/tags are shipped by the runtime
# package under the message package's own pbf/ prefix.
PROTOBUF_WELL_KNOWN_TYPES_TO_PBF = {
    '.google.protobuf.Any': ('rosidl_protozero_runtime', 'Any'),
    '.google.protobuf.Timestamp': ('builtin_interfaces', 'Time'),
    '.google.protobuf.Duration': ('builtin_interfaces', 'Duration'),
    '.google.protobuf.Empty': ('std_msgs', 'Empty'),
}

# Well-known types without a runtime ROS mapping.
PROTOBUF_UNSUPPORTED_WELL_KNOWN_TYPES = {
    '.google.protobuf.Struct': (
        "it is a dynamically typed map; use an explicit message instead"),
    '.google.protobuf.Value': (
        "it is a dynamically typed value; use an explicit field instead"),
    '.google.protobuf.ListValue': (
        "it is a dynamically typed list; use a repeated field instead"),
    '.google.protobuf.NullValue': (
        "it is a dynamically typed null; presence has no ROS equivalent"),
    **{
        f'.google.protobuf.{name}': (
            "it is a nullable wrapper and ROS has no unset message field; use a "
            "message with an explicit presence flag, or a plain scalar field")
        for name in (
            'DoubleValue',
            'FloatValue',
            'Int64Value',
            'UInt64Value',
            'Int32Value',
            'UInt32Value',
            'BoolValue',
            'StringValue',
            'BytesValue',
        )
    },
    '.google.protobuf.FieldMask': (
        "ROS has no field mask type; use a repeated string field instead"),
}


def check_well_known_type_supported(type_name: str) -> None:
    message = PROTOBUF_UNSUPPORTED_WELL_KNOWN_TYPES.get(type_name)
    if message is not None:
        raise RuntimeError(
            f"Unsupported well-known type '{type_name.lstrip('.')}': {message}")


def is_synthetic_oneof(message: DescriptorProto, oneof_idx: int) -> bool:
    """True for the one-field oneofs protoc creates for `optional` fields."""
    return any(
        f.proto3_optional
        for f in message.field
        if f.HasField('oneof_index') and f.oneof_index == oneof_idx
    )


def is_oneof_member(
        field: FieldDescriptorProto,
        message: DescriptorProto,
) -> bool:
    """True when `field` belongs to a oneof declared by the .proto author."""
    if not isinstance(field, FieldDescriptorProto):
        return False

    if not field.HasField('oneof_index'):
        return False

    return not is_synthetic_oneof(message, field.oneof_index)


def has_field_flag(
        field: FieldDescriptorProto | OneofDescriptorProto,
        syntax: str | None = None,
) -> bool:
    """True when the IDL needs a `boolean has_<field>` next to the value."""
    if isinstance(field, FieldDescriptorProto):
        if field.proto3_optional:
            return True

        if field.HasField('oneof_index'):
            return False

        if (
                field.HasField('label')
                and
                field.label == FieldDescriptorProto.Label.LABEL_REQUIRED
        ):
            return False

        if (
                syntax == 'proto2'
                and
                field.HasField('label')
                and
                field.label == FieldDescriptorProto.Label.LABEL_OPTIONAL
        ):
            return True

        if field.HasField('options') and field.options.HasExtension(rosidl_field):
            opts = field.options.Extensions[rosidl_field]
            return opts.optional

        if field.HasField('label'):
            match field.label:
                case FieldDescriptorProto.Label.LABEL_OPTIONAL | FieldDescriptorProto.Label.LABEL_REPEATED:
                    return False
    elif isinstance(field, OneofDescriptorProto):
        if field.HasField('options') and field.options.HasExtension(rosidl_oneof):
            opts = field.options.Extensions[rosidl_oneof]
            return opts.optional

    return False


def fields_with_presence(message: DescriptorProto, syntax: str) -> set[str]:
    """Names of generated presence flags for a message under its file syntax."""
    return {
        field.name
        for field in (*message.oneof_decl, *message.field)
        if has_field_flag(field, syntax)
    }


def has_decode_field_flag(field: FieldDescriptorProto | OneofDescriptorProto) -> bool:
    if has_field_flag(field):
        return False

    if (
            isinstance(field, FieldDescriptorProto)
            and
            field.HasField('label')
            and
            field.label == FieldDescriptorProto.Label.LABEL_REPEATED
    ):
        return False

    return True
