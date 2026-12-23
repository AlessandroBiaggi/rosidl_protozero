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

"""Tests for the proto2idl entry point and the import path.

The templates are rendered with empy, whose stdout proxy does not survive
pytest's output capture, so every translation runs in a subprocess.
"""

import json
import os
import pathlib
import subprocess
import sys

import pytest


def _run_python(script, *args):
    return subprocess.run(
        [sys.executable, '-c', script, *map(str, args)],
        capture_output=True,
        text=True,
    )


def _protobuf_include_dir():
    candidates = []
    pkg_config = subprocess.run(
        ['pkg-config', '--variable=includedir', 'protobuf'],
        capture_output=True,
        text=True,
    )
    if pkg_config.returncode == 0 and pkg_config.stdout.strip():
        candidates.append(pathlib.Path(pkg_config.stdout.strip()))
    candidates.extend([
        pathlib.Path('/usr/include'),
        pathlib.Path('/usr/local/include'),
    ])
    for candidate in candidates:
        if (candidate / 'google/protobuf/timestamp.proto').is_file():
            return candidate
    pytest.skip('Google protobuf well-known .proto files are not installed')


def test_translate_single_file(tmp_path):
    (tmp_path / 'single.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Single {\n'
        '  int32 value = 1;\n'
        '}\n'
    )

    output_path = tmp_path / 'out'
    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter.command import TranslateProto2Idl\n'
        'extension = TranslateProto2Idl("proto2idl")\n'
        'assert extension.input_format == "proto"\n'
        'assert extension.output_format == "idl"\n'
        'print("\\n".join(extension.translate(\n'
        '    package_name="test_pkg",\n'
        '    interface_files=[sys.argv[1]],\n'
        '    include_paths=[],\n'
        '    output_path=sys.argv[2],\n'
        ')))\n',
        f'{tmp_path}:single.proto',
        output_path,
    )
    assert result.returncode == 0, result.stderr

    assert (output_path / 'msg' / 'Single.idl').is_file()
    assert (output_path / 'msg' / 'SingleStamped.idl').is_file()
    assert f'{output_path}:msg/Single.idl' in result.stdout


def test_proto2_optional_fields_get_presence_flags(tmp_path):
    (tmp_path / 'legacy.proto').write_text(
        'syntax = "proto2";\n'
        'import "rosidl_protozero/options.proto";\n'
        '\n'
        'message Legacy {\n'
        '  required int32 required_value = 1 [\n'
        '    (rosidl_protozero.rosidl_field).optional = true\n'
        '  ];\n'
        '  optional int32 value = 2 [\n'
        '    (rosidl_protozero.rosidl_field).optional = false\n'
        '  ];\n'
        '  optional string label = 3;\n'
        '  required int32 required_false = 4 [\n'
        '    (rosidl_protozero.rosidl_field).optional = false\n'
        '  ];\n'
        '}\n'
    )

    output_path = tmp_path / 'out'
    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter.command import TranslateProto2Idl\n'
        'extension = TranslateProto2Idl("proto2idl")\n'
        'print("\\n".join(extension.translate(\n'
        '    package_name="test_pkg",\n'
        '    interface_files=[sys.argv[1]],\n'
        '    include_paths=[],\n'
        '    output_path=sys.argv[2],\n'
        ')))\n',
        f'{tmp_path}:legacy.proto',
        output_path,
    )
    assert result.returncode == 0, result.stderr

    idl = (output_path / 'msg' / 'Legacy.idl').read_text()
    assert 'boolean has_required_value;' not in idl
    assert 'boolean has_required_false;' not in idl
    assert 'boolean has_value;' in idl
    assert 'boolean has_label;' in idl
    assert "Warning: proto2 required field 'Legacy.required_value'" in result.stderr
    assert "does not make it optional" in result.stderr
    assert "Warning: proto2 required field 'Legacy.required_false'" in result.stderr
    assert "Warning: proto2 optional field 'Legacy.value'" not in result.stderr


def test_translate_maps_excludes_map_entries_from_pkts(tmp_path):
    (tmp_path / 'maps.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Maps {\n'
        '  map<string, int32> by_name = 1;\n'
        '  map<int32, string> by_id = 2;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:maps.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(
            pathlib.Path(__file__).parents[1] / 'resource'),
    }))

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'maps.idls',
        tmp_path / 'maps.pkts',
        tmp_path / 'out.pb',
    )
    assert result.returncode == 0, result.stderr

    output_dir = tmp_path / 'out' / 'msg'
    assert (output_dir / 'Maps.idl').is_file()
    assert (output_dir / 'MapsStamped.idl').is_file()
    assert (output_dir / 'MapsByNameEntry.idl').is_file()
    assert (output_dir / 'MapsByNameEntryStamped.idl').is_file()
    assert (output_dir / 'MapsByIdEntry.idl').is_file()
    assert (output_dir / 'MapsByIdEntryStamped.idl').is_file()
    idl_paths = set((tmp_path / 'maps.idls').read_text().splitlines())
    assert {
        f'{tmp_path}/out:msg/MapsByNameEntry.idl',
        f'{tmp_path}/out:msg/MapsByNameEntryStamped.idl',
        f'{tmp_path}/out:msg/MapsByIdEntry.idl',
        f'{tmp_path}/out:msg/MapsByIdEntryStamped.idl',
    } <= idl_paths

    packet_messages = {
        row.split(':', 2)[1]
        for row in (tmp_path / 'maps.pkts').read_text().splitlines()
    }
    assert 'Maps' in packet_messages
    assert 'Maps.ByNameEntry' not in packet_messages
    assert 'Maps.ByIdEntry' not in packet_messages


def test_translate_with_imported_descriptor_set(tmp_path):
    (tmp_path / 'dep.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Dep {\n'
        '  int32 id = 1;\n'
        '}\n'
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "dep.proto";\n'
        '\n'
        'message Main {\n'
        '  Dep dep = 1;\n'
        '}\n'
    )

    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "dep.pb"}',
            str(tmp_path / 'dep.proto'),
        ],
        check=True,
        capture_output=True,
    )

    output_dir = tmp_path / 'out'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("main.proto"))],\n'  # noqa: E501
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        '    include_tuples=[("dep_pkg", pathlib.Path(sys.argv[4]))],\n'
        ')\n',
        tmp_path,
        output_dir,
        tmp_path / 'main.pb',
        tmp_path / 'dep.pb',
    )
    assert result.returncode == 0, result.stderr

    content = (output_dir / 'msg' / 'Main.idl').read_text()
    assert content.startswith(
        '// generated from rosidl_protozero_adapter/resource/msg.idl.em\n'
        '// generated code does not contain a copyright notice\n'
    )
    assert '#include <dep_pkg/msg/Dep.idl>' in content


def _translate_descriptor_sets(tmp_path, input_names, *, include_dir_tuples=True):
    """Translate .pb/.proto inputs without going through the CMake wrapper."""
    inputs = ', '.join(
        f'(pathlib.Path(sys.argv[1]), pathlib.Path("{name}"))'
        for name in input_names
    )
    include = (
        '[(pathlib.Path(sys.argv[1]), pathlib.Path("."))]'
        if include_dir_tuples else '[]'
    )
    return _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        f'    input_tuples=[{inputs}],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        f'    include_dir_tuples={include},\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'out.pb',
    )


def test_translate_pb_only_without_sources(tmp_path):
    (tmp_path / 'only.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Only {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "only.pb"}',
            str(tmp_path / 'only.proto'),
        ],
        check=True,
        capture_output=True,
    )
    (tmp_path / 'only.proto').unlink()

    result = _translate_descriptor_sets(
        tmp_path, ['only.pb'], include_dir_tuples=False)
    assert result.returncode == 0, result.stderr

    assert (tmp_path / 'out' / 'msg' / 'Only.idl').is_file()
    assert (tmp_path / 'out' / 'msg' / 'OnlyStamped.idl').is_file()


def test_translate_accepts_identical_duplicate_descriptor(tmp_path):
    (tmp_path / 'same.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Same {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "same.pb"}',
            str(tmp_path / 'same.proto'),
        ],
        check=True,
        capture_output=True,
    )

    result = _translate_descriptor_sets(
        tmp_path, ['same.proto', 'same.pb'])
    assert result.returncode == 0, result.stderr

    assert (tmp_path / 'out' / 'msg' / 'Same.idl').is_file()


def test_translate_rejects_conflicting_duplicate_descriptor(tmp_path):
    (tmp_path / 'same.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Same {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "same.pb"}',
            str(tmp_path / 'same.proto'),
        ],
        check=True,
        capture_output=True,
    )
    # The source no longer matches the checked-in descriptor set.
    (tmp_path / 'same.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Same {\n'
        '  int32 value = 1;\n'
        '  int32 other = 2;\n'
        '}\n'
    )

    result = _translate_descriptor_sets(
        tmp_path, ['same.proto', 'same.pb'])
    assert result.returncode != 0
    assert "Conflicting file descriptors 'same.proto'" in result.stderr
    assert not (tmp_path / 'out' / 'msg').exists()



def test_any_well_known_type_maps_to_runtime_message(tmp_path):
    (tmp_path / 'any.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "google/protobuf/any.proto";\n'
        '\n'
        'message Holder {\n'
        '  google.protobuf.Any value = 1;\n'
        '}\n'
    )

    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("any.proto"))],\n'  # noqa: E501
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'any.pb',
    )
    assert result.returncode == 0, result.stderr
    generated = (tmp_path / 'out' / 'msg' / 'Holder.idl').read_text()
    assert 'rosidl_protozero_runtime::msg::Any value' in generated
    assert '#include <rosidl_protozero_runtime/msg/Any.idl>' in generated


def _translate_proto_text(tmp_path, file_name, content):
    (tmp_path / file_name).write_text(content)

    return _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))],\n'  # noqa: E501
        '    output_dir=pathlib.Path(sys.argv[3]),\n'
        '    output_file=pathlib.Path(sys.argv[4]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        ')\n',
        tmp_path,
        file_name,
        tmp_path / 'out',
        tmp_path / 'out.pb',
    )


def test_service_generates_ros_srv_idl(tmp_path):
    proto = (
        'syntax = "proto3";\n'
        'package example;\n'
        '\n'
        'message PingRequest {\n'
        '  int32 value = 1;\n'
        '}\n'
        '\n'
        'message PingResponse {\n'
        '  string result = 1;\n'
        '}\n'
        '\n'
        'service Api {\n'
        '  rpc Ping (PingRequest) returns (PingResponse);\n'
        '}\n'
    )
    result = _translate_proto_text(
        tmp_path,
        'service.proto',
        proto,
    )

    assert result.returncode == 0, result.stderr
    generated = (tmp_path / 'out' / 'srv' / 'ExampleApiPing.idl').read_text()
    assert 'module test_pkg' in generated
    assert 'module srv' in generated
    assert 'struct ExampleApiPing_Request' in generated
    assert 'int32 value;' in generated
    assert 'struct ExampleApiPing_Response' in generated
    assert 'string result;' in generated

    from rosidl_parser.definition import IdlLocator, Service
    from rosidl_parser.parser import parse_idl_file

    idl_file = tmp_path / 'out' / 'srv' / 'ExampleApiPing.idl'
    parsed = parse_idl_file(IdlLocator(idl_file.parent, idl_file.name))
    services = parsed.content.get_elements_of_type(Service)
    assert len(services) == 1
    assert services[0].namespaced_type.name == 'ExampleApiPing'
    assert len(services[0].request_message.structure.members) == 1
    assert len(services[0].response_message.structure.members) == 1

    arguments_file = tmp_path / 'service_arguments.json'
    main_output_dir = tmp_path / 'main_out'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:service.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(main_output_dir),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    main_result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'service.idls',
        tmp_path / 'service.pkts',
        tmp_path / 'main.pb',
    )
    assert main_result.returncode == 0, main_result.stderr
    assert (
        f'{main_output_dir}:srv/ExampleApiPing.idl'
        in (tmp_path / 'service.idls').read_text().splitlines()
    )


@pytest.mark.parametrize(
    ('file_name', 'content', 'error'),
    (
        pytest.param(
            'streaming_service.proto',
            'syntax = "proto3";\n'
            '\n'
            'message Ping {\n'
            '  int32 value = 1;\n'
            '}\n'
            '\n'
            'service Api {\n'
            '  rpc Send (stream Ping) returns (Ping);\n'
            '}\n',
            "streaming method 'Api.Send' is not supported",
            id='streaming_service',
        ),
        pytest.param(
            'file_extend.proto',
            'syntax = "proto2";\n'
            '\n'
            'message Base {\n'
            '  optional int32 value = 1;\n'
            '  extensions 100 to 199;\n'
            '}\n'
            '\n'
            'extend Base {\n'
            '  optional int32 extra = 100;\n'
            '}\n',
            "'extend' at file scope is not translated",
            id='file_level_extend',
        ),
        pytest.param(
            'message_extend.proto',
            'syntax = "proto2";\n'
            '\n'
            'message Base {\n'
            '  optional int32 value = 1;\n'
            '  extensions 100 to 199;\n'
            '}\n'
            '\n'
            'message Holder {\n'
            '  extend Base {\n'
            '    optional int32 extra = 100;\n'
            '  }\n'
            '}\n',
            "'extend' inside message 'Holder' is not translated",
            id='message_level_extend',
        ),
        pytest.param(
            'default.proto',
            'syntax = "proto2";\n'
            '\n'
            'message Config {\n'
            '  optional int32 retries = 1 [default = 3];\n'
            '}\n',
            "proto2 default of field 'retries'",
            id='proto2_default',
        ),
        pytest.param(
            'group.proto',
            'syntax = "proto2";\n'
            '\n'
            'message WithGroup {\n'
            '  optional group Inner = 1 {\n'
            '    optional int32 value = 2;\n'
            '  }\n'
            '}\n',
            'group field',
            id='group',
        ),
        pytest.param(
            'collision.proto',
            'syntax = "proto3";\n'
            '\n'
            'message Foo {\n'
            '  message Bar {\n'
            '    int32 value = 1;\n'
            '  }\n'
            '}\n'
            '\n'
            'message FooBar {\n'
            '  int32 value = 1;\n'
            '}\n',
            'Generated name collisions',
            id='flattened_collision',
        ),
    ),
)
def test_unsupported_construct_is_rejected(tmp_path, file_name, content, error):
    result = _translate_proto_text(tmp_path, file_name, content)

    assert result.returncode != 0
    assert error in result.stderr


# The checks run in order and stop at the first unsupported construct.
def test_only_the_first_unsupported_construct_is_reported(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'both.proto',
        'syntax = "proto2";\n'
        '\n'
        'message WithGroup {\n'
        '  optional group Inner = 1 {\n'
        '    optional int32 value = 2;\n'
        '  }\n'
        '}\n'
        '\n'
        'service Api {\n'
        '  rpc Send (WithGroup) returns (WithGroup);\n'
        '}\n',
    )

    assert result.returncode != 0
    assert 'group field' in result.stderr


def _translate_with_options(tmp_path, file_name, message_text):
    (tmp_path / file_name).write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "rosidl_protozero/options.proto";\n'
        '\n'
        f'{message_text}'
    )

    return _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))],\n'  # noqa: E501
        '    output_dir=pathlib.Path(sys.argv[3]),\n'
        '    output_file=pathlib.Path(sys.argv[4]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        ')\n',
        tmp_path,
        file_name,
        tmp_path / 'out',
        tmp_path / 'out.pb',
    )


@pytest.mark.parametrize(
    ('file_name', 'message_text', 'error'),
    (
            pytest.param(
                'bounded.proto',
                'message Bounded {\n'
                '  repeated int32 values = 1 [(rosidl_protozero.rosidl_field).sequence_size ='
                ' ROSIDL_SEQUENCE_BOUNDED_SIZE];\n'
                '}\n',
                'must have a sequence capacity',
                id='bounded_sequence_without_capacity',
            ),
            pytest.param(
                'narrow.proto',
                'message Narrow {\n'
                '  string text = 1 [(rosidl_protozero.rosidl_field).type = ROSIDL_TYPE_INT32];\n'
                '}\n',
                'cannot be converted to IDL type',
                id='field_type_not_convertible',
            ),
            pytest.param(
                'enum.proto',
                'enum BadEnum {\n'
                '  option (rosidl_protozero.rosidl_enum) = { sequence_capacity: 2 };\n'
                '  BAD_ENUM_UNKNOWN = 0;\n'
                '}\n',
                'Enum BadEnum cannot have sequence capacity or size',
                id='enum_sequence_capacity',
            ),
            pytest.param(
                'oneof.proto',
                'message BadOneof {\n'
                '  oneof pick {\n'
                '    option (rosidl_protozero.rosidl_oneof) = { sequence_capacity: 2 };\n'
                '    int32 number = 1;\n'
                '  }\n'
                '}\n',
                'Oneof pick cannot have sequence capacity or size',
                id='oneof_sequence_capacity',
            ),
            pytest.param(
                'oneof_type.proto',
                'message BadOneofType {\n'
                '  oneof pick {\n'
                '    option (rosidl_protozero.rosidl_oneof).type = ROSIDL_TYPE_FLOAT32;\n'
                '    int32 number = 1;\n'
                '  }\n'
                '}\n',
                'cannot be converted to IDL type',
                id='oneof_type_not_convertible',
            ),
            pytest.param(
                'oneof_overflow.proto',
                'message Overflow {\n'
                '  oneof pick {\n'
                '    option (rosidl_protozero.rosidl_oneof).type = ROSIDL_TYPE_UINT8;\n'
                '    int32 number = 300;\n'
                '  }\n'
                '}\n',
                "discriminator type 'uint8' cannot hold field number 300",
                id='oneof_discriminator_overflow',
            ),
    ),
)
def test_invalid_option_is_rejected(tmp_path, file_name, message_text, error):
    result = _translate_with_options(tmp_path, file_name, message_text)

    assert result.returncode != 0
    assert error in result.stderr


def test_fixed_size_sequence(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'fixed.proto',
        'message Fixed {\n'
        '  repeated int32 values = 1 [(rosidl_protozero.rosidl_field) = {\n'
        '    sequence_size: ROSIDL_SEQUENCE_FIXED_SIZE\n'
        '    sequence_capacity: 3\n'
        '  }];\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr
    generated = (tmp_path / 'out' / 'msg' / 'Fixed.idl').read_text()
    assert 'int32 values[3];' in generated


def test_fixed_size_sequence_without_capacity_fails(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'fixed.proto',
        'message Fixed {\n'
        '  repeated int32 values = 1 '
        '[(rosidl_protozero.rosidl_field).sequence_size ='
        ' ROSIDL_SEQUENCE_FIXED_SIZE];\n'
        '}\n',
    )

    assert result.returncode != 0
    assert 'must have a sequence capacity greater than zero' in result.stderr


def test_fixed_size_sequence_with_zero_capacity_fails(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'fixed.proto',
        'message Fixed {\n'
        '  repeated int32 values = 1 [(rosidl_protozero.rosidl_field) = {\n'
        '    sequence_size: ROSIDL_SEQUENCE_FIXED_SIZE\n'
        '    sequence_capacity: 0\n'
        '  }];\n'
        '}\n',
    )

    assert result.returncode != 0
    assert 'must have a sequence capacity greater than zero' in result.stderr


# The default enum message holds its value in a uint32, so a negative value has
# no constant to map to and must be reported instead of written out.
def test_oneof_discriminator_fits_a_wide_enough_type(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'oneof_fit.proto',
        'message Fits {\n'
        '  oneof pick {\n'
        '    option (rosidl_protozero.rosidl_oneof).type = ROSIDL_TYPE_UINT16;\n'
        '    int32 number = 300;\n'
        '  }\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr
    content = (tmp_path / 'out' / 'msg' / 'Fits.idl').read_text()
    assert 'uint16 pick;' in content
    assert 'const uint16 PICK__ONEOF__NUMBER = 300;' in content


def test_negative_enum_value_is_rejected(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'negative.proto',
        'enum Sign {\n'
        '  SIGN_UNKNOWN = 0;\n'
        '  SIGN_DOWN = -1;\n'
        '}\n',
    )

    assert result.returncode != 0
    assert "Enum Sign has values that do not fit the IDL type 'uint32'" in result.stderr
    assert 'SIGN_DOWN (-1)' in result.stderr


def test_negative_enum_value_fits_a_signed_type(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'signed.proto',
        'enum Sign {\n'
        '  option (rosidl_protozero.rosidl_enum).type = ROSIDL_TYPE_INT32;\n'
        '  SIGN_UNKNOWN = 0;\n'
        '  SIGN_DOWN = -1;\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr
    content = (tmp_path / 'out' / 'msg' / 'Sign.idl').read_text()
    assert 'const int32 SIGN_DOWN = -1;' in content


def test_retyped_floats_are_spelled_float_and_double(tmp_path):
    result = _translate_with_options(
        tmp_path,
        'floats.proto',
        'message Floats {\n'
        '  float widened = 1 [(rosidl_protozero.rosidl_field).type = ROSIDL_TYPE_FLOAT64];\n'
        '  double narrowed = 2 [(rosidl_protozero.rosidl_field).type = ROSIDL_TYPE_FLOAT32];\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr
    content = (tmp_path / 'out' / 'msg' / 'Floats.idl').read_text()
    assert 'double widened;' in content
    assert 'float narrowed;' in content
    assert 'float32' not in content
    assert 'float64' not in content


def _assert_name_rejection(tmp_path, result, *snippets):
    assert result.returncode != 0
    for snippet in snippets:
        assert snippet in result.stderr, result.stderr
    assert not (tmp_path / 'out' / 'msg').exists()


def test_stamped_wrapper_member_collision_is_rejected(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'header.proto',
        'syntax = "proto3";\n'
        '\n'
        'message Header {\n'
        '  int32 seq = 1;\n'
        '}\n',
    )

    _assert_name_rejection(
        tmp_path, result, 'Generated stamped struct members', "'header'")


def test_stamped_struct_name_collision_is_rejected(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'pose.proto',
        'syntax = "proto3";\n'
        '\n'
        'message Pose {\n'
        '}\n'
        '\n'
        'message PoseStamped {\n'
        '  int32 value = 1;\n'
        '}\n',
    )

    _assert_name_rejection(
        tmp_path, result, 'Generated struct names', 'PoseStamped')


def test_field_name_collision_is_rejected(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'camel.proto',
        'syntax = "proto2";\n'
        '\n'
        'message Camel {\n'
        '  optional int32 fooBar = 1;\n'
        '  optional int32 foo_bar = 2;\n'
        '}\n',
    )

    _assert_name_rejection(
        tmp_path, result, 'Generated struct members', "'foo_bar'")


def test_required_field_does_not_collide_with_optional_flag(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'presence.proto',
        'syntax = "proto2";\n'
        '\n'
        'message Presence {\n'
        '  required int32 x = 1;\n'
        '  optional int32 has_x = 2;\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr


def test_enum_constant_collision_is_rejected(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'enum_const.proto',
        'syntax = "proto2";\n'
        '\n'
        'enum Kind {\n'
        '  FOO_BAR = 0;\n'
        '  foo_bar = 1;\n'
        '}\n',
    )

    _assert_name_rejection(
        tmp_path, result, 'Generated constants', "'FOO_BAR'")


@pytest.mark.parametrize(
    ('file_name', 'content'),
    (
        pytest.param(
            'self.proto',
            'syntax = "proto3";\n'
            '\n'
            'message Node {\n'
            '  Node next = 1;\n'
            '}\n',
            id='self',
        ),
        pytest.param(
            'mutual.proto',
            'syntax = "proto3";\n'
            '\n'
            'message A {\n'
            '  B b = 1;\n'
            '}\n'
            '\n'
            'message B {\n'
            '  A a = 1;\n'
            '}\n',
            id='mutual',
        ),
    ),
)
def test_recursive_message_is_rejected(tmp_path, file_name, content):
    result = _translate_proto_text(tmp_path, file_name, content)

    assert result.returncode != 0
    assert 'Recursive message' in result.stderr
    assert 'only repeated fields may be recursive' in result.stderr


def test_repeated_recursion_is_allowed(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'repeated.proto',
        'syntax = "proto3";\n'
        '\n'
        'message Node {\n'
        '  repeated Node next = 1;\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr
    content = (tmp_path / 'out' / 'msg' / 'Node.idl').read_text()
    assert 'sequence<test_pkg::msg::Node> next;' in content


def test_digit_in_field_name_is_preserved(tmp_path):
    result = _translate_proto_text(
        tmp_path,
        'digits.proto',
        'syntax = "proto2";\n'
        '\n'
        'message Digits {\n'
        '  optional int32 foo2 = 1;\n'
        '  optional int32 foo_2 = 2;\n'
        '}\n',
    )

    assert result.returncode == 0, result.stderr
    content = (tmp_path / 'out' / 'msg' / 'Digits.idl').read_text()
    assert 'int32 foo2;' in content
    assert 'int32 foo_2;' in content
    assert 'int32 foo_2_2;' not in content


def test_generated_includes_are_deterministic(tmp_path):
    (tmp_path / 'a.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message A {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'b.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message B {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "b.proto";\n'
        'import "a.proto";\n'
        '\n'
        'message Main {\n'
        '  A a = 1;\n'
        '  B b = 2;\n'
        '}\n'
    )

    script = (
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("a.proto")),\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("b.proto")),\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("main.proto")),\n'
        '    ],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        ')\n'
    )

    outputs = []
    for seed in ('0', '1', '12345'):
        output_dir = tmp_path / f'out_{seed}'
        env = os.environ.copy()
        env['PYTHONHASHSEED'] = seed
        result = subprocess.run(
            [
                sys.executable, '-c', script,
                str(tmp_path), str(output_dir), str(tmp_path / f'{seed}.pb'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert result.returncode == 0, result.stderr
        outputs.append({
            path.relative_to(output_dir): path.read_bytes()
            for path in output_dir.rglob('*.idl')
        })

    assert outputs[0] == outputs[1] == outputs[2]

    content = outputs[0][pathlib.Path('msg/Main.idl')].decode()
    assert content.index('#include <test_pkg/msg/A.idl>') < \
        content.index('#include <test_pkg/msg/B.idl>')


def test_cli_generates_pb2_and_manifest(tmp_path):
    (tmp_path / 'sub').mkdir()
    (tmp_path / 'sub' / 'item.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Item {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:sub/item.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    python_output_dir = tmp_path / 'python'
    python_manifest = tmp_path / 'python.pb2'

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        '    "--python-output-dir", sys.argv[5],\n'
        '    "--python-output-file", sys.argv[6],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'item.idls',
        tmp_path / 'item.pkts',
        tmp_path / 'out.pb',
        python_output_dir,
        python_manifest,
    )
    assert result.returncode == 0, result.stderr

    assert (python_output_dir / 'sub' / 'item_pb2.py').is_file()
    assert python_manifest.read_text().splitlines() == ['sub/item_pb2.py']

    import_result = _run_python(
        'import sys\n'
        'sys.path.insert(0, sys.argv[1])\n'
        'import sub.item_pb2\n'
        'message = sub.item_pb2.Item(value=3)\n'
        'assert sub.item_pb2.Item.FromString(\n'
        '    message.SerializeToString()).value == 3\n',
        python_output_dir,
    )
    assert import_result.returncode == 0, import_result.stderr


def test_cli_without_python_output_dir_is_unchanged(tmp_path):
    (tmp_path / 'single.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Single {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:single.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'single.idls',
        tmp_path / 'single.pkts',
        tmp_path / 'out.pb',
    )
    assert result.returncode == 0, result.stderr
    assert not list(tmp_path.rglob('*_pb2.py'))


def test_cli_python_output_dir_without_manifest_generates_modules(tmp_path):
    (tmp_path / 'only.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Only {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:only.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    python_output_dir = tmp_path / 'python'

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        '    "--python-output-dir", sys.argv[5],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'only.idls',
        tmp_path / 'only.pkts',
        tmp_path / 'out.pb',
        python_output_dir,
    )
    assert result.returncode == 0, result.stderr
    assert (python_output_dir / 'only_pb2.py').is_file()


def test_cli_python_manifest_without_output_dir_is_rejected(tmp_path):
    (tmp_path / 'only.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Only {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:only.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    python_manifest = tmp_path / 'python.pb2'

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        '    "--python-output-file", sys.argv[5],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'only.idls',
        tmp_path / 'only.pkts',
        tmp_path / 'out.pb',
        python_manifest,
    )
    assert result.returncode != 0
    assert 'requires a Python output directory' in result.stderr
    assert not python_manifest.exists()
    assert not list(tmp_path.rglob('*_pb2.py'))


def test_pb2_generation_rejects_unresolved_import(tmp_path):
    (tmp_path / 'dep.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Dep {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "dep.proto";\n'
        '\n'
        'message Main {\n'
        '  Dep dep = 1;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:main.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    python_output_dir = tmp_path / 'python'

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        '    "--python-output-dir", sys.argv[5],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'main.idls',
        tmp_path / 'main.pkts',
        tmp_path / 'out.pb',
        python_output_dir,
    )
    assert result.returncode != 0
    assert "test_pkg" in result.stderr
    assert "dep.proto" in result.stderr
    assert "dep_pb2" in result.stderr
    assert not (python_output_dir / 'main_pb2.py').exists()


def test_pb2_generation_accepts_declared_dependency_module(tmp_path):
    (tmp_path / 'dep.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Dep {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "dep.proto";\n'
        '\n'
        'message Main {\n'
        '  Dep dep = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "dep.pb"}',
            str(tmp_path / 'dep.proto'),
        ],
        check=True,
        capture_output=True,
    )

    output_dir = tmp_path / 'out'
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("main.proto"))],\n'  # noqa: E501
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        '    include_tuples=[("dep_pkg", pathlib.Path(sys.argv[4]))],\n'
        '    python_output_dir=pathlib.Path(sys.argv[5]),\n'
        '    dependency_pb2_modules=["dep_pb2"],\n'
        ')\n',
        tmp_path,
        output_dir,
        tmp_path / 'main.pb',
        tmp_path / 'dep.pb',
        python_output_dir,
    )
    assert result.returncode == 0, result.stderr
    generated = (python_output_dir / 'main_pb2.py').read_text()
    assert 'dep_pb2' in generated


def test_pb2_generation_from_descriptor_set_without_sources(tmp_path):
    (tmp_path / 'only.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Only {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "only.pb"}',
            str(tmp_path / 'only.proto'),
        ],
        check=True,
        capture_output=True,
    )
    (tmp_path / 'only.proto').unlink()

    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("only.pb"))],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'out.pb',
        python_output_dir,
    )
    assert result.returncode == 0, result.stderr
    assert (python_output_dir / 'only_pb2.py').is_file()


def test_conflicting_descriptors_do_not_write_pb2(tmp_path):
    (tmp_path / 'same.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Same {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "same.pb"}',
            str(tmp_path / 'same.proto'),
        ],
        check=True,
        capture_output=True,
    )
    (tmp_path / 'same.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Same {\n'
        '  int32 value = 1;\n'
        '  int32 other = 2;\n'
        '}\n'
    )
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("same.proto")),\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("same.pb")),\n'
        '    ],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'  # noqa: E501
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'out.pb',
        python_output_dir,
    )
    assert result.returncode != 0
    assert "Conflicting file descriptors 'same.proto'" in result.stderr
    assert not list(python_output_dir.rglob('*_pb2.py'))


def test_options_pb2_descriptor_name_uses_proto_root():
    result = _run_python(
        'from rosidl_protozero.options_pb2 import DESCRIPTOR\n'
        'print(DESCRIPTOR.name)\n'
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'rosidl_protozero/options.proto'


def test_pb2_generation_rejects_descriptor_dependency_without_module(tmp_path):
    (tmp_path / 'dep.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Dep {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "dep.proto";\n'
        '\n'
        'message Main {\n'
        '  Dep dep = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "dep.pb"}',
            str(tmp_path / 'dep.proto'),
        ],
        check=True,
        capture_output=True,
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [f'{tmp_path}:main.proto'],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'include_tuples': [f'dep_pkg:{tmp_path / "dep.pb"}'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    python_output_dir = tmp_path / 'python'

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        '    "--python-output-dir", sys.argv[5],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'main.idls',
        tmp_path / 'main.pkts',
        tmp_path / 'out.pb',
        python_output_dir,
    )
    assert result.returncode != 0
    assert 'dep.proto' in result.stderr
    assert 'dep_pb2' in result.stderr
    assert not list(python_output_dir.rglob('*_pb2.py'))


def test_pb2_generation_from_pb_resolves_adapter_options_and_well_known(tmp_path):
    from ament_index_python import get_package_share_directory

    options_pb = (
        pathlib.Path(get_package_share_directory('rosidl_protozero_adapter'))
        / 'proto' / 'rosidl_protozero' / 'options.pb'
    )
    assert options_pb.is_file()

    options_root = pathlib.Path(__file__).parents[1] / 'proto'
    protobuf_include_dir = _protobuf_include_dir()
    (tmp_path / 'uses.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "rosidl_protozero/options.proto";\n'
        'import "google/protobuf/timestamp.proto";\n'
        '\n'
        'message Uses {\n'
        '  int32 value = 1 [(rosidl_protozero.rosidl_field).type = ROSIDL_TYPE_INT8];\n'
        '  google.protobuf.Timestamp when = 2;\n'
        '}\n'
    )
    # Deliberately omit --include_imports: the adapter has to resolve both the
    # adapter options descriptor and the well-known source via its inputs.
    subprocess.run(
        [
            'protoc',
            f'-I{options_root}',
            f'-I{protobuf_include_dir}',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "uses.pb"}',
            str(tmp_path / 'uses.proto'),
        ],
        check=True,
        capture_output=True,
    )
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("uses.pb"))],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        '    protobuf_include_dirs=[pathlib.Path(sys.argv[5])],\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'out.pb',
        python_output_dir,
        protobuf_include_dir,
    )
    assert result.returncode == 0, result.stderr
    generated = sorted(
        p.relative_to(python_output_dir).as_posix()
        for p in python_output_dir.rglob('*_pb2.py')
    )
    assert generated == ['uses_pb2.py']
    import_result = _run_python(
        'import sys\n'
        'sys.path.insert(0, sys.argv[1])\n'
        'import uses_pb2\n'
        'message = uses_pb2.Uses(value=-2)\n'
        'message.when.seconds = 5\n'
        'parsed = uses_pb2.Uses.FromString(message.SerializeToString())\n'
        'assert parsed.value == -2\n'
        'assert parsed.when.seconds == 5\n'
        'print("ok")\n',
        python_output_dir,
    )
    assert import_result.returncode == 0, import_result.stderr
    assert import_result.stdout.strip() == 'ok'


def test_pb2_generation_rejects_missing_options_descriptor(tmp_path):
    options_root = pathlib.Path(__file__).parents[1] / 'proto'
    (tmp_path / 'uses.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "rosidl_protozero/options.proto";\n'
        '\n'
        'message Uses {\n'
        '  int32 value = 1 [(rosidl_protozero.rosidl_field).type = ROSIDL_TYPE_INT8];\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            f'-I{options_root}',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "uses.pb"}',
            str(tmp_path / 'uses.proto'),
        ],
        check=True,
        capture_output=True,
    )
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("uses.pb"))],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        '    options_descriptor=pathlib.Path(sys.argv[5]),\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'out.pb',
        python_output_dir,
        tmp_path / 'missing.pb',
    )
    assert result.returncode != 0
    assert 'Options descriptor' in result.stderr
    assert not list(python_output_dir.rglob('*_pb2.py'))


def test_cli_pb2_manifest_preserves_protoc_module_names(tmp_path):
    (tmp_path / 'foo-bar.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Hyphen {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'foo.baz.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Dotted {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    arguments_file = tmp_path / 'arguments.json'
    arguments_file.write_text(json.dumps({
        'package_name': 'test_pkg',
        'interface_tuples': [
            f'{tmp_path}:foo-bar.proto',
            f'{tmp_path}:foo.baz.proto',
        ],
        'include_dir_tuples': [f'{tmp_path}:.'],
        'output_dir': str(tmp_path / 'out'),
        'template_dir': str(pathlib.Path(__file__).parents[1] / 'resource'),
    }))
    python_output_dir = tmp_path / 'python'
    python_manifest = tmp_path / 'python.pb2'

    result = _run_python(
        'import sys\n'
        'from rosidl_protozero_adapter._main import main\n'
        'sys.exit(main([\n'
        '    "--arguments-file", sys.argv[1],\n'
        '    "--idl-output-file", sys.argv[2],\n'
        '    "--pkt-output-file", sys.argv[3],\n'
        '    "--pb-output-file", sys.argv[4],\n'
        '    "--python-output-dir", sys.argv[5],\n'
        '    "--python-output-file", sys.argv[6],\n'
        ']))\n',
        arguments_file,
        tmp_path / 'names.idls',
        tmp_path / 'names.pkts',
        tmp_path / 'out.pb',
        python_output_dir,
        python_manifest,
    )
    assert result.returncode == 0, result.stderr
    assert set(python_manifest.read_text().splitlines()) == {
        'foo/baz_pb2.py',
        'foo_bar_pb2.py',
    }
    assert (python_output_dir / 'foo' / 'baz_pb2.py').is_file()
    assert (python_output_dir / 'foo_bar_pb2.py').is_file()


def test_pb2_import_validation_uses_protoc_mangled_module_name(tmp_path):
    (tmp_path / 'dep.v1').mkdir()
    (tmp_path / 'dep.v1' / 'foo-bar.proto').write_text(
        'syntax = "proto3";\n'
        'package dep.v1;\n'
        '\n'
        'message Dep {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "dep.pb"}',
            str(tmp_path / 'dep.v1' / 'foo-bar.proto'),
        ],
        check=True,
        capture_output=True,
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "dep.v1/foo-bar.proto";\n'
        '\n'
        'message Main {\n'
        '  dep.v1.Dep dep = 1;\n'
        '}\n'
    )
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("main.proto"))],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'
        '    include_tuples=[("dep_pkg", pathlib.Path(sys.argv[5]))],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        '    dependency_pb2_modules=["dep.v1.foo_bar_pb2"],\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'main.pb',
        python_output_dir,
        tmp_path / 'dep.pb',
    )
    assert result.returncode == 0, result.stderr
    assert (python_output_dir / 'main_pb2.py').is_file()


def test_mixed_proto_and_pb_inputs_generate_pb2(tmp_path):
    (tmp_path / 'from_proto.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message FromProto {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'from_pb.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message FromPb {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "from_pb.pb"}',
            str(tmp_path / 'from_pb.proto'),
        ],
        check=True,
        capture_output=True,
    )
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("from_proto.proto")),\n'
        '        (pathlib.Path(sys.argv[1]), pathlib.Path("from_pb.pb")),\n'
        '    ],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'mixed.pb',
        python_output_dir,
    )
    assert result.returncode == 0, result.stderr
    assert sorted(
        p.relative_to(python_output_dir).as_posix()
        for p in python_output_dir.rglob('*_pb2.py')
    ) == ['from_pb_pb2.py', 'from_proto_pb2.py']
    import_result = _run_python(
        'import sys\n'
        'sys.path.insert(0, sys.argv[1])\n'
        'import from_pb_pb2\n'
        'import from_proto_pb2\n'
        'assert from_pb_pb2.FromPb(value=1).value == 1\n'
        'assert from_proto_pb2.FromProto(value=2).value == 2\n',
        python_output_dir,
    )
    assert import_result.returncode == 0, import_result.stderr


def test_pb2_generation_removes_stale_modules(tmp_path):
    (tmp_path / 'only.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Only {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    python_output_dir = tmp_path / 'python'
    (python_output_dir / 'old').mkdir(parents=True)
    stale = python_output_dir / 'old' / 'stale_pb2.py'
    stale.write_text('# stale\n')
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("only.proto"))],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("."))],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'only.pb',
        python_output_dir,
    )
    assert result.returncode == 0, result.stderr
    assert (python_output_dir / 'only_pb2.py').is_file()
    assert not stale.exists()


def test_pb2_generation_excludes_dependency_embedded_in_pb(tmp_path):
    (tmp_path / 'dep.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'message Dep {\n'
        '  int32 value = 1;\n'
        '}\n'
    )
    (tmp_path / 'main.proto').write_text(
        'syntax = "proto3";\n'
        '\n'
        'import "dep.proto";\n'
        '\n'
        'message Main {\n'
        '  Dep dep = 1;\n'
        '}\n'
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--descriptor_set_out={tmp_path / "dep.pb"}',
            str(tmp_path / 'dep.proto'),
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            '--include_imports',
            f'--descriptor_set_out={tmp_path / "main.pb"}',
            str(tmp_path / 'main.proto'),
        ],
        check=True,
        capture_output=True,
    )
    dep_python_dir = tmp_path / 'dep_python'
    dep_python_dir.mkdir()
    subprocess.run(
        [
            'protoc',
            '-I', str(tmp_path),
            f'--python_out={dep_python_dir}',
            str(tmp_path / 'dep.proto'),
        ],
        check=True,
        capture_output=True,
    )
    python_output_dir = tmp_path / 'python'
    result = _run_python(
        'import pathlib\n'
        'import sys\n'
        'from rosidl_protozero_adapter import translate\n'
        'translate(\n'
        '    package_name="test_pkg",\n'
        '    input_tuples=[(pathlib.Path(sys.argv[1]), pathlib.Path("main.pb"))],\n'
        '    output_dir=pathlib.Path(sys.argv[2]),\n'
        '    output_file=pathlib.Path(sys.argv[3]),\n'
        '    include_dir_tuples=[],\n'
        '    include_tuples=[("dep_pkg", pathlib.Path(sys.argv[5]))],\n'
        '    python_output_dir=pathlib.Path(sys.argv[4]),\n'
        '    dependency_pb2_modules=["dep_pb2"],\n'
        ')\n',
        tmp_path,
        tmp_path / 'out',
        tmp_path / 'out.pb',
        python_output_dir,
        tmp_path / 'dep.pb',
    )
    assert result.returncode == 0, result.stderr
    assert [
        path.relative_to(python_output_dir).as_posix()
        for path in python_output_dir.rglob('*_pb2.py')
    ] == ['main_pb2.py']

    import_result = _run_python(
        'import sys\n'
        'sys.path.insert(0, sys.argv[1])\n'
        'sys.path.insert(0, sys.argv[2])\n'
        'import main_pb2\n'
        'message = main_pb2.Main()\n'
        'message.dep.value = 7\n'
        'parsed = main_pb2.Main.FromString(message.SerializeToString())\n'
        'assert parsed.dep.value == 7\n',
        python_output_dir,
        dep_python_dir,
    )
    assert import_result.returncode == 0, import_result.stderr
