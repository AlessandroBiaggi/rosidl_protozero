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

from typing import Iterable

import pathlib

import google.protobuf.descriptor_pb2 as descriptor_pb2

from ament_index_python import get_package_share_directory

from rosidl_protozero_pycommon import \
    TemplateContext, \
    collect_messages, \
    filter_messages

from rosidl_protozero_adapter import PROTOBUF_WELL_KNOWN_TYPES_TO_IDL
from rosidl_protozero_adapter.utils import fields_with_presence

from ._cpp_naming_convention import CppNamingConvention
from ._descriptors import merge_descriptors


def _is_packable(field: descriptor_pb2.FieldDescriptorProto) -> bool:
    """Whether protobuf allows the field to use the packed encoding."""
    return (
        field.label == descriptor_pb2.FieldDescriptorProto.LABEL_REPEATED and
        field.type not in (
            descriptor_pb2.FieldDescriptorProto.TYPE_MESSAGE,
            descriptor_pb2.FieldDescriptorProto.TYPE_BYTES,
            descriptor_pb2.FieldDescriptorProto.TYPE_STRING,
        )
    )


def _is_packed(field: descriptor_pb2.FieldDescriptorProto, syntax: str) -> bool:
    """The wire form the field declares.

    An explicit ``[packed = ...]`` wins. Without it, proto3 packs packable
    repeated fields and proto2 does not. The syntax is resolved here, in
    Python, so the templates never depend on the protobuf version.
    """
    if field.HasField('options') and field.options.HasField('packed'):
        return field.options.packed
    return syntax == 'proto3'


def generate(
        *,
        package_name: str,
        input_tuples: Iterable[str],
        output_dir: pathlib.Path,
        template_dir: pathlib.Path = None,
        include_tuples: Iterable[str] = None,
        message_tuples: Iterable[str] = None,
) -> Iterable[pathlib.Path]:
    all_fdescs = {}
    for input_tuple in input_tuples:
        base_path, relative_path = input_tuple.rsplit(':', 1)

        with pathlib.Path(base_path, relative_path).open('rb') as f:
            data = f.read()

        fdescs = descriptor_pb2.FileDescriptorSet.FromString(data).file
        merge_descriptors(all_fdescs, fdescs, source=input_tuple)

    # An empty syntax is what protoc writes for files without a `syntax` line,
    # i.e. proto2.
    syntax_by_name = {}

    def _record_syntax(name, fdesc, msg):
        syntax_by_name[name] = fdesc.syntax or 'proto2'
        return msg

    all_messages = collect_messages(all_fdescs.values(), make_value=_record_syntax)
    field_flag_by_name = {
        name: fields_with_presence(message, syntax_by_name[name])
        if isinstance(message, descriptor_pb2.DescriptorProto)
        else set()
        for name, message in all_messages.items()
    }

    # The templates need the descriptor of every referenced type, not only the
    # ones this package generates: an enum imported from a dependency is
    # described by the dependency descriptor set, and only its descriptor knows
    # whether it was re-typed with rosidl_enum.
    all_types = dict(all_messages)

    if template_dir is None:
        share_dir = get_package_share_directory('rosidl_protozero_generator_cpp')
        share_dir = pathlib.Path(share_dir)
        template_dir = share_dir / 'resource'
        assert template_dir.is_dir(), f"Template directory '{template_dir}' does not exist"
    elif not template_dir.is_dir():
        raise RuntimeError(f"Template directory '{template_dir}' does not exist")

    naming_convention = CppNamingConvention(
        package_name=package_name,
    )

    proto_types = PROTOBUF_WELL_KNOWN_TYPES_TO_IDL.copy()
    for package_and_message_name in all_messages.keys():
        if package_and_message_name in proto_types:
            raise RuntimeError(f"Duplicate message {'.'.join(package_and_message_name)}")

        proto_types[package_and_message_name] = package_name, 'msg', naming_convention.struct(package_and_message_name)

    if include_tuples is not None:
        for include_tuple in include_tuples:
            dep_pkg_name, relpath = include_tuple.rsplit(':', 1)

            dep_shared_dir = get_package_share_directory(dep_pkg_name)
            dep_shared_dir = pathlib.Path(dep_shared_dir)

            with (dep_shared_dir / relpath).open('rb') as f:
                data = f.read()

            dep_fdescs = descriptor_pb2.FileDescriptorSet.FromString(data).file
            dep_messages = collect_messages(dep_fdescs)
            for dep_msg_name, dep_msg in dep_messages.items():
                if dep_msg_name in proto_types:
                    raise RuntimeError(f"Duplicate message {'.'.join(dep_msg_name)}")

                proto_types[dep_msg_name] = dep_pkg_name, 'msg', naming_convention.struct(dep_msg_name)
                all_types[dep_msg_name] = dep_msg

    # proto_types and the template globals keep every message, so a filtered
    # message still resolves the types it references; only the generated
    # headers are restricted to the selection.
    messages_to_generate = filter_messages(all_messages, message_tuples)

    template_ctx = TemplateContext(
        resolve_paths=[template_dir],
        globals={
            'package_name': package_name,
            'naming_convention': naming_convention,
            'proto_types': proto_types,
            'all_messages': all_messages,
            'all_types': all_types,
            'field_flag_by_name': field_flag_by_name,
        },
    )

    output_files = []
    for pkg_and_msg_name, message in messages_to_generate.items():
        interface_header_output_file = output_dir / naming_convention.struct_interface_header_path(pkg_and_msg_name)
        interface_header_output_file = interface_header_output_file.resolve().absolute()

        tags_header_output_file = output_dir / naming_convention.struct_tags_header_path(pkg_and_msg_name)
        tags_header_output_file = tags_header_output_file.resolve().absolute()

        values_header_output_file = output_dir / naming_convention.struct_values_header_path(pkg_and_msg_name)
        values_header_output_file = values_header_output_file.resolve().absolute()

        encode_header_output_file = output_dir / naming_convention.struct_encode_header_path(pkg_and_msg_name)
        encode_header_output_file = encode_header_output_file.resolve().absolute()

        decode_header_output_file = output_dir / naming_convention.struct_decode_header_path(pkg_and_msg_name)
        decode_header_output_file = decode_header_output_file.resolve().absolute()

        clear_header_output_file = output_dir / naming_convention.struct_clear_header_path(pkg_and_msg_name)
        clear_header_output_file = clear_header_output_file.resolve().absolute()

        if isinstance(message, descriptor_pb2.DescriptorProto):
            syntax = syntax_by_name[pkg_and_msg_name]
            packed_fields = {
                field.number
                for field in message.field
                if _is_packable(field) and _is_packed(field, syntax)
            }
        else:
            packed_fields = set()

        ctx_locals = {
            'pkg_and_msg_name': pkg_and_msg_name,
            'message': message,
            'packed_fields': packed_fields,
        }

        try:
            template_ctx.expand_template(
                template_name='msg.hpp.em',
                output_file=interface_header_output_file,
                locals=ctx_locals,
            )

            # An enum wrapper has no tags, but the values it declares; a
            # message has the opposite.
            if isinstance(message, descriptor_pb2.DescriptorProto):
                template_ctx.expand_template(
                    template_name='msg__tags.hpp.em',
                    output_file=tags_header_output_file,
                    locals=ctx_locals,
                )

            template_ctx.expand_template(
                template_name='msg__clear.hpp.em',
                output_file=clear_header_output_file,
                locals=ctx_locals,
            )

            template_ctx.expand_template(
                template_name='msg__encode.hpp.em',
                output_file=encode_header_output_file,
                locals=ctx_locals,
            )

            template_ctx.expand_template(
                template_name='msg__decode.hpp.em',
                output_file=decode_header_output_file,
                locals=ctx_locals,
            )

            if isinstance(message, descriptor_pb2.EnumDescriptorProto):
                template_ctx.expand_template(
                    template_name='msg__values.hpp.em',
                    output_file=values_header_output_file,
                    locals=ctx_locals,
                )
        except Exception as e:
            raise RuntimeError(f"Error processing message {message.name}") from e

        output_files.append(interface_header_output_file)
        if isinstance(message, descriptor_pb2.DescriptorProto):
            output_files.append(tags_header_output_file)
        elif isinstance(message, descriptor_pb2.EnumDescriptorProto):
            output_files.append(values_header_output_file)
        output_files.append(clear_header_output_file)
        output_files.append(encode_header_output_file)
        output_files.append(decode_header_output_file)

    return output_files
