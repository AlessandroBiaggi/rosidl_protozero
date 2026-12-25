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

import argparse
import json
import os
import pathlib
import sys

from ament_index_python import get_package_share_directory

from ._translate import _translate_with_pb_files


def main(argv: List[str] = sys.argv[1:]) -> int:
    parser = argparse.ArgumentParser(
        description="Convert Protobuf files to .idl",
    )

    parser.add_argument(
        '--package-name', type=str, default=None,
        help='The name of the package',
    )
    parser.add_argument(
        '--arguments-file', type=pathlib.Path, required=True,
        help='The JSON file containing the non-idl tuples to convert to .idl',
    )
    parser.add_argument(
        '--output-dir', type=pathlib.Path, default=None,
        help='The base directory to create .idl files in',
    )
    parser.add_argument(
        '--template-dir', type=pathlib.Path, default=None,
        help='The directory containing the templates',
    )
    parser.add_argument(
        '--idl-output-file', type=pathlib.Path, required=True,
        help='The output file containing the tuples for the generated .idl files'
    )
    parser.add_argument(
        '--pkt-output-file', type=pathlib.Path, required=True,
        help='The output file containing proto, message, regular IDL, and stamped IDL paths'
    )
    parser.add_argument(
        '--pb-output-file', type=pathlib.Path, required=True,
        help='The output .pb file'
    )
    parser.add_argument(
        '--python-output-dir', type=pathlib.Path, default=None,
        help='The base directory to create *_pb2.py files in'
    )
    parser.add_argument(
        '--python-output-file', type=pathlib.Path, default=None,
        help='The output manifest listing generated *_pb2.py files'
    )

    args = parser.parse_args(argv)
    if not (args.arguments_file.exists() and args.arguments_file.is_file()):
        print(
            f"Arguments file {args.arguments_file} does not exist or is not a file",
            file=sys.stderr,
        )
        return -1

    with open(str(args.arguments_file), 'r') as h:
        arguments = json.load(h)

    if args.package_name:
        arguments['package_name'] = args.package_name
    elif 'package_name' not in arguments:
        print(
            "Package name is required",
            file=sys.stderr,
        )
        return -1

    if args.output_dir:
        arguments['output_dir'] = args.output_dir
    elif 'output_dir' in arguments:
        arguments['output_dir'] = pathlib.Path(arguments['output_dir'])
    else:
        print(
            "Output directory is required",
            file=sys.stderr,
        )
        return -1

    # The arguments file may carry the output directory instead of the CLI.
    output_dir = arguments['output_dir']
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.template_dir:
        arguments['template_dir'] = args.template_dir
    elif 'template_dir' in arguments:
        arguments['template_dir'] = pathlib.Path(arguments['template_dir'])

    if args.python_output_dir:
        arguments['python_output_dir'] = args.python_output_dir
    elif 'python_output_dir' in arguments:
        arguments['python_output_dir'] = pathlib.Path(arguments['python_output_dir'])

    if args.python_output_file:
        arguments['python_output_file'] = args.python_output_file
    elif 'python_output_file' in arguments:
        arguments['python_output_file'] = pathlib.Path(arguments['python_output_file'])

    if (
            arguments.get('python_output_file') is not None
            and arguments.get('python_output_dir') is None
    ):
        print(
            "A Python output manifest requires a Python output directory",
            file=sys.stderr,
        )
        return -1

    if 'interface_tuples' not in arguments:
        print(
            f"Arguments file {args.arguments_file} is not valid: 'interface_tuples' is required",
            file=sys.stderr,
        )
        return -1

    if 'include_dir_tuples' not in arguments:
        # A .pb-only package has no sources to resolve imports against; the
        # descriptor set carries every file it needs.
        arguments['include_dir_tuples'] = []

    idl_tuples = []
    interface_tuples = []
    include_dir_tuples = []
    include_pb_tuples = []

    for interface_tuple in arguments['interface_tuples']:
        base_path, relative_path = map(pathlib.Path, interface_tuple.rsplit(':', 1))
        interface_tuples.append((base_path, relative_path))

    pb_share_paths = {
        (base_path / relative_path).resolve(): relative_path
        for base_path, relative_path in interface_tuples
        if relative_path.suffix == '.pb'
    }
    pb_share_paths[args.pb_output_file.resolve()] = pathlib.Path(args.pb_output_file.name)

    for include_dir_tuple in arguments['include_dir_tuples']:
        base_path, relative_path = map(pathlib.Path, include_dir_tuple.rsplit(':', 1))
        include_dir_tuples.append((base_path, relative_path))

    if 'dependency_tuples' in arguments:
        for dependency_tuple in arguments['dependency_tuples']:
            dependency_package, relative_path = dependency_tuple.split(':', 1)
            dependency_share = get_package_share_directory(dependency_package)
            dependency_share = pathlib.Path(dependency_share)

            include_pb_tuples.append((dependency_package, dependency_share / relative_path))

    protobuf_include_dirs = [
        pathlib.Path(path)
        for path in arguments.get('protobuf_include_dirs', [])
    ]
    options_descriptor = arguments.get('options_descriptor', None)
    if options_descriptor is not None:
        options_descriptor = pathlib.Path(options_descriptor)

    try:
        paths_names_and_idl_files, service_idl_files, python_files = _translate_with_pb_files(
            package_name=arguments['package_name'],
            input_tuples=interface_tuples,
            output_dir=arguments['output_dir'],
            output_file=args.pb_output_file,
            template_dir=arguments.get('template_dir', None),
            include_dir_tuples=include_dir_tuples,
            include_tuples=include_pb_tuples,
            message_tuples=arguments.get('message_tuples', None),
            python_output_dir=arguments.get('python_output_dir', None),
            dependency_pb2_modules=arguments.get('dependency_pb2_modules', []),
            protobuf_include_dirs=protobuf_include_dirs,
            options_descriptor=options_descriptor,
        )
        for _proto_pkg_name, _service_name, service_idl_file in service_idl_files:
            idl_tuples.append((
                None,
                None,
                service_idl_file.relative_to(output_dir),
                None,
                False,
            ))
        for (
                _proto_path,
                pb_file,
                message_name,
                interface_file,
                stamped_interface_file,
                is_map_entry,
        ) in paths_names_and_idl_files:
            pb_relpath = pb_share_paths.get(pb_file.resolve())
            if pb_relpath is None:
                raise RuntimeError(f"No installed share path for descriptor set '{pb_file}'")
            idl_tuples.append((
                pb_relpath,
                '.'.join(message_name),
                interface_file.relative_to(output_dir),
                stamped_interface_file.relative_to(output_dir),
                is_map_entry,
            ))
    except Exception as e:
        raise RuntimeError(f"Could not translate tuples: {interface_tuples}: {e}") from e

    try:
        args.idl_output_file.parent.mkdir(parents=True, exist_ok=True)
        args.pkt_output_file.parent.mkdir(parents=True, exist_ok=True)

        with (
            args.idl_output_file.open('w') as f,
            args.pkt_output_file.open('w') as g,
        ):
            for (
                    pb_relpath,
                    message_name,
                    interface_relpath,
                    stamped_interface_relpath,
                    is_map_entry,
            ) in idl_tuples:
                f.write(f"{output_dir}:{interface_relpath}\n".replace(os.sep, '/'))
                if stamped_interface_relpath is not None:
                    f.write(f"{output_dir}:{stamped_interface_relpath}\n".replace(os.sep, '/'))

                # Map entries need ROS IDLs, but are not protobuf messages.
                if pb_relpath is not None and not is_map_entry:
                    g.write(
                        (
                            f"{pb_relpath}:{message_name}:"
                            f"{interface_relpath}:{stamped_interface_relpath}\n"
                        ).replace(os.sep, '/'))

        python_output_file = arguments.get('python_output_file', None)
        if python_output_file is not None:
            python_output_file = pathlib.Path(python_output_file)
            python_output_file.parent.mkdir(parents=True, exist_ok=True)
            with python_output_file.open('w') as h:
                for python_file in python_files:
                    h.write(f"{python_file.as_posix()}\n")
    except Exception as e:
        raise RuntimeError("Could not write output file") from e

    return 0
