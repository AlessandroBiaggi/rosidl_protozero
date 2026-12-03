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

from typing import List

import pathlib
import tempfile

from rosidl_cli.command.helpers import interface_path_as_tuple
from rosidl_cli.command.translate.extensions import TranslateCommandExtension

from .._translate import translate


class TranslateProto2Idl(TranslateCommandExtension):
    @property
    def input_format(self) -> str:
        return 'proto'

    @property
    def output_format(self) -> str:
        return 'idl'

    def translate(
            self,
            package_name: str,
            interface_files: List[str],
            include_paths: List[str],
            output_path: pathlib.Path,
    ) -> List[str]:
        output_path = pathlib.Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)

        input_tuples = []
        for interface_file in interface_files:
            prefix, relative_path = interface_path_as_tuple(interface_file)
            input_tuples.append((
                pathlib.Path(prefix or '.').resolve(),
                pathlib.Path(relative_path),
            ))

        include_dir_tuples = []
        include_tuples = []

        # protoc only accepts files below a --proto_path, so every interface
        # file drags its own directory in unless the caller already did.
        known_dirs = set()
        for base_path, relative_path in input_tuples:
            directory = (base_path / relative_path.parent).resolve()
            if directory not in known_dirs:
                known_dirs.add(directory)
                include_dir_tuples.append((directory, pathlib.Path('.')))

        for include_path in map(pathlib.Path, include_paths):
            include_dir_tuples.append(
                (include_path.resolve(), pathlib.Path('.')))
            # Dependency packages ship descriptor sets next to their protos;
            # they are what lets protoc resolve imported message types.
            for descriptor_set in sorted(include_path.glob('*.pb')):
                include_tuples.append((include_path.name, descriptor_set))

        with tempfile.TemporaryDirectory() as temporary_dir:
            translated = translate(
                package_name=package_name,
                input_tuples=input_tuples,
                output_dir=output_path,
                output_file=pathlib.Path(temporary_dir) / 'descriptors.pb',
                include_dir_tuples=include_dir_tuples,
                include_tuples=include_tuples,
            )

            translated_interface_files = []
            for _parts, _name, output_file, stamped_output_file in translated:
                for interface_file in (output_file, stamped_output_file):
                    if interface_file is None:
                        # Service IDLs have no stamped wrapper.
                        continue
                    relative_path = interface_file.relative_to(output_path)
                    translated_interface_files.append(
                        f'{output_path}:{relative_path.as_posix()}')

        return translated_interface_files
