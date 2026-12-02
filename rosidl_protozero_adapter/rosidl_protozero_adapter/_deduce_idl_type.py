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

from typing import Dict
from typing import Tuple

from google.protobuf.descriptor_pb2 import \
    FieldDescriptorProto, \
    EnumDescriptorProto, \
    OneofDescriptorProto
from rosidl_protozero.options_pb2 import \
    RosidlType, \
    rosidl_field, \
    rosidl_enum, \
    rosidl_oneof

from .utils import check_well_known_type_supported

PROTOBUF_FIELD_TYPES_TO_IDL = {
    FieldDescriptorProto.TYPE_DOUBLE: 'double',
    FieldDescriptorProto.TYPE_FLOAT: 'float',
    FieldDescriptorProto.TYPE_INT32: 'int32',
    FieldDescriptorProto.TYPE_INT64: 'int64',
    FieldDescriptorProto.TYPE_UINT32: 'uint32',
    FieldDescriptorProto.TYPE_UINT64: 'uint64',
    FieldDescriptorProto.TYPE_SINT32: 'int32',
    FieldDescriptorProto.TYPE_SINT64: 'int64',
    FieldDescriptorProto.TYPE_FIXED32: 'uint32',
    FieldDescriptorProto.TYPE_FIXED64: 'uint64',
    FieldDescriptorProto.TYPE_SFIXED32: 'int32',
    FieldDescriptorProto.TYPE_SFIXED64: 'int64',
    FieldDescriptorProto.TYPE_BOOL: 'boolean',
    FieldDescriptorProto.TYPE_STRING: 'string',
    FieldDescriptorProto.TYPE_BYTES: 'sequence<octet>',
}

ROSIDL_FIELD_TYPE = {
    RosidlType.ROSIDL_TYPE_BOOLEAN: 'boolean',
    RosidlType.ROSIDL_TYPE_BYTE: 'octet',
    RosidlType.ROSIDL_TYPE_CHAR: 'char',
    RosidlType.ROSIDL_TYPE_FLOAT32: 'float',
    RosidlType.ROSIDL_TYPE_FLOAT64: 'double',
    RosidlType.ROSIDL_TYPE_INT8: 'int8',
    RosidlType.ROSIDL_TYPE_UINT8: 'uint8',
    RosidlType.ROSIDL_TYPE_INT16: 'int16',
    RosidlType.ROSIDL_TYPE_UINT16: 'uint16',
    RosidlType.ROSIDL_TYPE_INT32: 'int32',
    RosidlType.ROSIDL_TYPE_UINT32: 'uint32',
    RosidlType.ROSIDL_TYPE_INT64: 'int64',
    RosidlType.ROSIDL_TYPE_UINT64: 'uint64',
    RosidlType.ROSIDL_TYPE_STRING: 'string',
    RosidlType.ROSIDL_TYPE_WSTRING: 'wstring',
}

IDL_INTEGER_RANGES = {
    'int8': (-(2 ** 7), 2 ** 7 - 1),
    'uint8': (0, 2 ** 8 - 1),
    'int16': (-(2 ** 15), 2 ** 15 - 1),
    'uint16': (0, 2 ** 16 - 1),
    'int32': (-(2 ** 31), 2 ** 31 - 1),
    'uint32': (0, 2 ** 32 - 1),
    'int64': (-(2 ** 63), 2 ** 63 - 1),
    'uint64': (0, 2 ** 64 - 1),
}

PROTOBUF_ROSIDL_CONVERTIBLE_TYPES = {
    (FieldDescriptorProto.TYPE_DOUBLE,
     FieldDescriptorProto.TYPE_FLOAT):
        (RosidlType.ROSIDL_TYPE_FLOAT32,
         RosidlType.ROSIDL_TYPE_FLOAT64),
    (FieldDescriptorProto.TYPE_INT32,
     FieldDescriptorProto.TYPE_INT64,
     FieldDescriptorProto.TYPE_SINT32,
     FieldDescriptorProto.TYPE_SINT64,
     FieldDescriptorProto.TYPE_SFIXED32,
     FieldDescriptorProto.TYPE_SFIXED64):
        (RosidlType.ROSIDL_TYPE_INT8,
         RosidlType.ROSIDL_TYPE_INT16,
         RosidlType.ROSIDL_TYPE_INT32,
         RosidlType.ROSIDL_TYPE_INT64),
    (FieldDescriptorProto.TYPE_UINT32,
     FieldDescriptorProto.TYPE_UINT64,
     FieldDescriptorProto.TYPE_FIXED32,
     FieldDescriptorProto.TYPE_FIXED64):
        (RosidlType.ROSIDL_TYPE_UINT8,
         RosidlType.ROSIDL_TYPE_UINT16,
         RosidlType.ROSIDL_TYPE_UINT32,
         RosidlType.ROSIDL_TYPE_UINT64),
    (FieldDescriptorProto.TYPE_BOOL,):
        (RosidlType.ROSIDL_TYPE_BOOLEAN,),
    (FieldDescriptorProto.TYPE_STRING,):
        (RosidlType.ROSIDL_TYPE_STRING,
         RosidlType.ROSIDL_TYPE_WSTRING),
    (FieldDescriptorProto.TYPE_ENUM,):
        (RosidlType.ROSIDL_TYPE_INT8,
         RosidlType.ROSIDL_TYPE_INT16,
         RosidlType.ROSIDL_TYPE_INT32,
         RosidlType.ROSIDL_TYPE_INT64,
         RosidlType.ROSIDL_TYPE_UINT8,
         RosidlType.ROSIDL_TYPE_UINT16,
         RosidlType.ROSIDL_TYPE_UINT32,
         RosidlType.ROSIDL_TYPE_UINT64),
}


def _check_enum_values_fit(enum: EnumDescriptorProto, idl_type: str) -> None:
    """Reject enum values the IDL constant type cannot hold.

    The constants file emits one constant per value, typed after the enum
    message. protobuf allows negative values and values beyond a narrow type,
    which such a constant cannot represent.
    """
    bounds = IDL_INTEGER_RANGES.get(idl_type)
    if bounds is None:
        return
    minimum, maximum = bounds
    rejected = [
        f"{value.name} ({value.number})"
        for value in enum.value
        if not minimum <= value.number <= maximum
    ]
    if not rejected:
        return

    raise RuntimeError(
        f"Enum {enum.name} has values that do not fit the IDL type '{idl_type}': "
        f"{', '.join(rejected)}; ROS IDL emits each value as a '{idl_type}' constant, "
        "so select a signed or wider type with (rosidl_protozero.rosidl_enum).type")


def deduce_idl_type(
        field: FieldDescriptorProto | EnumDescriptorProto | OneofDescriptorProto,
        proto_types: Dict[Tuple[str, ...], Tuple[str, ...]],
) -> str:
    if isinstance(field, FieldDescriptorProto):
        if field.type == FieldDescriptorProto.TYPE_BYTES:
            t = 'rosidl_protozero_runtime::msg::Bytes'
        elif field.type in PROTOBUF_FIELD_TYPES_TO_IDL:
            t = PROTOBUF_FIELD_TYPES_TO_IDL[field.type]
        elif field.type in (FieldDescriptorProto.TYPE_MESSAGE, FieldDescriptorProto.TYPE_ENUM):
            check_well_known_type_supported(field.type_name)

            _, *type_name = field.type_name.split('.')
            type_name = tuple(type_name)

            if type_name not in proto_types:
                raise RuntimeError(f"Unknown message '{field.type_name}'")

            t = '::'.join(proto_types[type_name])
        else:
            raise RuntimeError(f"Field {field.name} of type {field.type} cannot be converted to IDL")

        if field.HasField('options') and field.options.HasExtension(rosidl_field):
            opts = field.options.Extensions[rosidl_field]

            if opts.HasField('type'):
                if not any(field.type in proto_types and opts.type in rosidl_types
                           for proto_types, rosidl_types in PROTOBUF_ROSIDL_CONVERTIBLE_TYPES.items()):
                    raise RuntimeError(
                        f"Field {field.name} of type {field.type} cannot be converted to IDL type {opts.type}")
                t = ROSIDL_FIELD_TYPE[opts.type]
    elif isinstance(field, EnumDescriptorProto):
        t = PROTOBUF_FIELD_TYPES_TO_IDL[FieldDescriptorProto.TYPE_UINT32]

        if field.HasField('options') and field.options.HasExtension(rosidl_enum):
            opts = field.options.Extensions[rosidl_enum]

            if opts.HasField('type'):
                if not any(FieldDescriptorProto.TYPE_ENUM in proto_types and opts.type in rosidl_types
                           for proto_types, rosidl_types in PROTOBUF_ROSIDL_CONVERTIBLE_TYPES.items()):
                    raise RuntimeError(f"Enum {field.name} cannot be converted to IDL type {opts.type}")
                t = ROSIDL_FIELD_TYPE[opts.type]

            if opts.HasField('sequence_capacity') or opts.HasField('sequence_size'):
                raise RuntimeError(f"Enum {field.name} cannot have sequence capacity or size")

        _check_enum_values_fit(field, t)
    elif isinstance(field, OneofDescriptorProto):
        t = PROTOBUF_FIELD_TYPES_TO_IDL[FieldDescriptorProto.TYPE_UINT32]

        if field.HasField('options') and field.options.HasExtension(rosidl_oneof):
            opts = field.options.Extensions[rosidl_oneof]

            if opts.HasField('type'):
                if not any(FieldDescriptorProto.TYPE_ENUM in proto_types and opts.type in rosidl_types
                           for proto_types, rosidl_types in PROTOBUF_ROSIDL_CONVERTIBLE_TYPES.items()):
                    raise RuntimeError(f"Oneof {field.name} cannot be converted to IDL type {opts.type}")
                t = ROSIDL_FIELD_TYPE[opts.type]

            if opts.HasField('sequence_capacity') or opts.HasField('sequence_size'):
                raise RuntimeError(f"Oneof {field.name} cannot have sequence capacity or size")
    else:
        raise RuntimeError(f"Field {field.name} of type {type(field)} cannot be converted to IDL")

    return t
