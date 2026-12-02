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

"""Message filtering (MESSAGE_TUPLES) coverage.

The tests run the real entry points in a subprocess: the generators use empy,
whose stdout proxy does not survive pytest's in-process capture swaps.

list_generated() feeds the CMake custom command's OUTPUT list, so a selection
that differs from what generate() writes would break the build; one test pins
them against each other.
"""

import json
import pathlib
import subprocess
import sys

import pytest

PROTO_DIR = pathlib.Path(__file__).resolve().parents[1] / 'proto'


def _run(module, *args):
    return subprocess.run(
        [sys.executable, '-m', module, *args],
        capture_output=True,
        text=True,
    )


def _translate(tmp_path, message_tuples=None, proto='base.proto'):
    output_dir = tmp_path / 'idl'
    output_dir.mkdir(parents=True)

    arguments = {
        'package_name': 'filtering',
        'interface_tuples': [f'{PROTO_DIR}:{proto}'],
        'include_dir_tuples': [f'{PROTO_DIR}:.'],
        'output_dir': str(output_dir),
    }
    if message_tuples is not None:
        arguments['message_tuples'] = message_tuples

    arguments_file = tmp_path / 'adapter.json'
    arguments_file.write_text(json.dumps(arguments))

    result = _run(
        'rosidl_protozero_adapter',
        '--arguments-file', str(arguments_file),
        '--idl-output-file', str(tmp_path / 'idl.txt'),
        '--pkt-output-file', str(tmp_path / 'pkt.txt'),
        '--pb-output-file', str(tmp_path / 'base.pb'),
    )
    return result, tmp_path / 'idl.txt', tmp_path / 'pkt.txt'


def _message_names(idl_tuples_file):
    names = set()
    for line in idl_tuples_file.read_text().splitlines():
        stem = pathlib.Path(line.rsplit(':', 1)[1]).stem
        if not stem.endswith('Stamped'):
            names.add(stem)
    return names


def test_filter_tuple_validates_prefix():
    from rosidl_protozero_pycommon import filter_tuples

    assert filter_tuples(
        'base', 'f.proto', allowed=['A'], tuples=['base:f.proto:A'],
    ) == ['A']

    with pytest.raises(ValueError, match='expected it to start with'):
        filter_tuples('base', 'g.proto', allowed=['A'], tuples=['base:f.proto:A'])


def test_translate_generates_only_requested_messages(tmp_path):
    result, idl_tuples, _ = _translate(tmp_path, ['base.proto:Nested'])

    assert result.returncode == 0, result.stderr
    assert _message_names(idl_tuples) == {'Nested'}


def test_translate_keeps_referenced_messages(tmp_path):
    result, idl_tuples, _ = _translate(tmp_path, ['base.proto:Scalars'])

    assert result.returncode == 0, result.stderr
    # Scalars has a Sample and a Nested field, so both must be generated too.
    assert _message_names(idl_tuples) == {'Nested', 'Sample', 'Scalars'}


def test_translate_rejects_unknown_message(tmp_path):
    result, _, _ = _translate(tmp_path, ['base.proto:Nope'])

    assert result.returncode != 0
    assert "Unknown value 'Nope'" in result.stderr


def test_translate_rejects_ambiguous_bare_name(tmp_path):
    result, _, _ = _translate(
        tmp_path, ['ambiguous.proto:Item'], proto='ambiguous.proto')

    assert result.returncode != 0
    assert "Ambiguous value 'Item'" in result.stderr
    assert 'Outer.Item' in result.stderr


def test_pkt_metadata_has_both_relative_idl_paths(tmp_path):
    result, _, pkt_tuples = _translate(tmp_path)

    assert result.returncode == 0, result.stderr
    rows = pkt_tuples.read_text().splitlines()
    assert rows
    assert all(not pathlib.Path(row.split(':')[0]).is_absolute() for row in rows)
    assert all(str(tmp_path) not in row for row in rows)
    assert all(len(row.split(':')) == 4 for row in rows)
    assert all(row.startswith('base.pb:') for row in rows)
    assert all(row.endswith('.idl:msg/SampleStamped.idl') for row in rows if ':Sample:' in row)


def test_pkt_metadata_points_to_input_pb(tmp_path):
    result, _, _ = _translate(tmp_path)
    assert result.returncode == 0, result.stderr

    output_dir = tmp_path / 'pb_idl'
    arguments_file = tmp_path / 'pb_adapter.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'filtering',
        'interface_tuples': [f'{tmp_path}:base.pb'],
        'output_dir': str(output_dir),
    }))

    result = _run(
        'rosidl_protozero_adapter',
        '--arguments-file', str(arguments_file),
        '--idl-output-file', str(tmp_path / 'pb_idl.txt'),
        '--pkt-output-file', str(tmp_path / 'pb_pkt.txt'),
        '--pb-output-file', str(tmp_path / 'unused.pb'),
    )
    assert result.returncode == 0, result.stderr
    assert all(
        row.startswith('base.pb:')
        for row in (tmp_path / 'pb_pkt.txt').read_text().splitlines()
    )


def test_translate_selects_nested_message_by_full_name(tmp_path):
    result, idl_tuples, _ = _translate(
        tmp_path, ['ambiguous.proto:Outer.Item'], proto='ambiguous.proto')

    assert result.returncode == 0, result.stderr
    assert _message_names(idl_tuples) == {'OuterItem'}


def test_translate_selects_a_message_and_its_nested_reference(tmp_path):
    result, idl_tuples, _ = _translate(
        tmp_path, ['ambiguous.proto:Outer'], proto='ambiguous.proto')

    assert result.returncode == 0, result.stderr
    assert _message_names(idl_tuples) == {'Outer', 'OuterItem'}


def test_cmake_message_tuples_filter_the_generated_interfaces():
    """rosidl_protozero_tests_dep requests only ``DepItem`` through CMake.

    DepInner and DepMode must still be generated (reference closure) and
    Unrelated must be absent from the .idl resource and both header trees.
    """
    from ament_index_python import get_package_prefix
    from ament_index_python.resources import get_resource

    include_dir = (
            pathlib.Path(get_package_prefix('rosidl_protozero_tests_dep'))
            / 'include'
            / 'rosidl_protozero_tests_dep'
            / 'rosidl_protozero_tests_dep'
    )

    msg_headers = {path.name for path in (include_dir / 'msg').glob('*.hpp')}
    pbf_headers = {path.name for path in (include_dir / 'pbf').glob('*.hpp')}

    for headers in (msg_headers, pbf_headers):
        assert {'dep_item.hpp', 'dep_inner.hpp', 'dep_mode.hpp'} <= headers
        assert 'unrelated.hpp' not in headers

    content, _ = get_resource(
        'rosidl_protozero_interfaces', 'rosidl_protozero_tests_dep')
    idl_files = set(content.splitlines())

    assert {'msg/DepItem.idl', 'msg/DepInner.idl', 'msg/DepMode.idl'} <= idl_files
    assert 'msg/Unrelated.idl' not in idl_files


def test_generated_headers_match_listed_headers(tmp_path):
    result, _, _ = _translate(tmp_path)
    assert result.returncode == 0, result.stderr

    output_dir = tmp_path / 'cpp'
    (output_dir / 'pbf' / 'detail').mkdir(parents=True)

    arguments_file = tmp_path / 'generator.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'filtering',
        'interface_tuples': [f'{tmp_path}:base.pb'],
        'output_dir': str(output_dir),
        'message_tuples': ['base.pb:Scalars'],
    }))

    listed = _run(
        'rosidl_protozero_generator_cpp',
        '--generator-arguments-file', str(arguments_file), 'list',
    )
    assert listed.returncode == 0, listed.stderr

    generated = _run(
        'rosidl_protozero_generator_cpp',
        '--generator-arguments-file', str(arguments_file), 'generate',
    )
    assert generated.returncode == 0, generated.stderr

    listed_files = {
        str(pathlib.Path(path).resolve()) for path in listed.stdout.split()
    }
    produced_files = {
        str(path.resolve()) for path in output_dir.rglob('*.hpp')
    }

    assert produced_files == listed_files
    header = (output_dir / 'pbf' / 'scalars.hpp').read_text()
    assert header.startswith(
        '// generated from rosidl_protozero_generator_cpp/resource/msg.hpp.em\n'
        '// generated code does not contain a copyright notice\n'
    )
    assert {pathlib.Path(path).stem for path in produced_files} == {
        'nested', 'nested__clear', 'nested__decode', 'nested__encode', 'nested__tags',
        'sample', 'sample__clear', 'sample__decode', 'sample__encode', 'sample__values',
        'scalars', 'scalars__clear', 'scalars__decode', 'scalars__encode', 'scalars__tags',
    }


def test_well_known_descriptors_are_not_generated(tmp_path):
    """A descriptor set built with --include_imports carries the google files.

    They map onto existing ROS messages and must stay out of both the listed
    and the generated outputs, or the CMake custom command declares files that
    are never produced.
    """
    proto_dir = tmp_path / 'proto'
    proto_dir.mkdir()
    (proto_dir / 'with_stamp.proto').write_text(
        'syntax = "proto3";\n'
        'import "google/protobuf/timestamp.proto";\n'
        'message WithStamp { google.protobuf.Timestamp stamp = 1; }\n'
    )

    descriptor_set = tmp_path / 'with_stamp.pb'
    subprocess.run(
        [
            'protoc',
            f'-I{proto_dir}',
            '--include_imports',
            f'--descriptor_set_out={descriptor_set}',
            'with_stamp.proto',
        ],
        check=True,
        capture_output=True,
    )

    output_dir = tmp_path / 'cpp'
    (output_dir / 'pbf' / 'detail').mkdir(parents=True)

    arguments_file = tmp_path / 'generator.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'filtering',
        'interface_tuples': [f'{tmp_path}:with_stamp.pb'],
        'output_dir': str(output_dir),
        'message_tuples': ['with_stamp.pb:WithStamp'],
    }))

    listed = _run(
        'rosidl_protozero_generator_cpp',
        '--generator-arguments-file', str(arguments_file), 'list',
    )
    assert listed.returncode == 0, listed.stderr

    generated = _run(
        'rosidl_protozero_generator_cpp',
        '--generator-arguments-file', str(arguments_file), 'generate',
    )
    assert generated.returncode == 0, generated.stderr

    listed_files = {
        str(pathlib.Path(path).resolve()) for path in listed.stdout.split()
    }
    produced_files = {
        str(path.resolve()) for path in output_dir.rglob('*.hpp')
    }

    assert produced_files == listed_files
    assert not any('google' in path for path in listed_files)
