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
    collect_messages, \
    filter_messages

from ._cpp_naming_convention import CppNamingConvention
from ._descriptors import merge_descriptors


def list_generated(
        *,
        package_name: str,
        input_tuples: Iterable[str],
        output_dir: pathlib.Path,
        message_tuples: Iterable[str] = None,
) -> Iterable[pathlib.Path]:
    all_fdescs = {}
    for input_tuple in input_tuples:
        base_path_or_pkg, relative_path = input_tuple.rsplit(':', 1)

        if pathlib.Path(base_path_or_pkg).is_absolute():
            base_path = pathlib.Path(base_path_or_pkg)
        else:
            pkg_share_dir = get_package_share_directory(base_path_or_pkg)
            base_path = pathlib.Path(pkg_share_dir)

        with (base_path / relative_path).open('rb') as f:
            data = f.read()

        fdescs = descriptor_pb2.FileDescriptorSet.FromString(data).file
        merge_descriptors(all_fdescs, fdescs, source=input_tuple)

    all_messages = collect_messages(all_fdescs.values())

    naming_convention = CppNamingConvention(
        package_name=package_name,
    )

    # Must select exactly what generate() writes, otherwise the CMake custom
    # command declares outputs that are never produced.
    messages_to_generate = filter_messages(all_messages, message_tuples)

    generated_files = [
        *map(lambda m: output_dir / naming_convention.struct_interface_header_path(m), messages_to_generate),
        *(
            output_dir / naming_convention.struct_tags_header_path(name)
            for name, m in messages_to_generate.items() if isinstance(m, descriptor_pb2.DescriptorProto)
        ),
        *(
            output_dir / naming_convention.struct_clear_header_path(name)
            for name in messages_to_generate
        ),
        *(
            output_dir / naming_convention.struct_values_header_path(name)
            for name, m in messages_to_generate.items() if isinstance(m, descriptor_pb2.EnumDescriptorProto)
        ),
        *map(lambda m: output_dir / naming_convention.struct_encode_header_path(m), messages_to_generate),
        *map(lambda m: output_dir / naming_convention.struct_decode_header_path(m), messages_to_generate),
    ]

    generated_files = map(pathlib.Path.resolve, generated_files)
    generated_files = map(pathlib.Path.absolute, generated_files)

    return generated_files
