"""Differential tests against google.protobuf.

The C++ side is reached through ``interop_tool``: ``encode <case>`` prints the
encoded payload as hex, ``decode <case> <hex>`` prints one ``key=value`` line
per field and exits with the decode status. Comparing bytes with protobuf is
not meaningful (proto3 writers are free to emit explicit defaults), so these
tests always compare decoded messages.
"""

import pathlib
import subprocess
import sys
import tempfile

import pytest

PROTO_DIR = pathlib.Path(__file__).resolve().parents[1] / 'proto'


def _tool():
    from ament_index_python import get_package_prefix

    prefix = pathlib.Path(get_package_prefix('rosidl_protozero_tests'))
    return prefix / 'lib' / 'rosidl_protozero_tests' / 'interop_tool'


@pytest.fixture(scope='session')
def protos():
    output_dir = tempfile.mkdtemp(prefix='rosidl_protozero_tests_')
    subprocess.run(
        [
            'protoc',
            f'-I{PROTO_DIR}',
            f'--python_out={output_dir}',
            'base.proto',
            'legacy.proto',
        ],
        check=True,
        capture_output=True,
    )

    sys.path.insert(0, output_dir)

    import base_pb2
    import legacy_pb2

    return base_pb2, legacy_pb2


def _run(*args):
    return subprocess.run([str(_tool()), *args], capture_output=True, text=True)


def _fields(stdout):
    fields = {}
    for line in stdout.splitlines():
        key, _, value = line.partition('=')
        fields[key] = value
    return fields


def test_interfaces_resource_is_registered():
    from ament_index_python.resources import get_resource

    content, _ = get_resource('rosidl_protozero_interfaces', 'rosidl_protozero_tests')
    lines = content.splitlines()
    assert 'msg/Scalars.idl' in lines
    assert 'msg/Legacy.idl' in lines


def test_encode_scalars_matches_protobuf(protos):
    base_pb2, _ = protos

    result = _run('encode', 'scalars')
    assert result.returncode == 0, result.stderr

    message = base_pb2.Scalars.FromString(bytes.fromhex(result.stdout.strip()))
    assert message.double_value == 1.5
    assert message.float_value == -2.25
    assert message.int_value == -7
    assert message.long_value == 1234567890123
    assert message.uint_value == 42
    assert message.ulong_value == 9876543210
    assert message.zigzag_value == -100
    assert message.zigzag_long_value == -9000000000
    assert message.fixed_value == 3735928559
    assert message.fixed_long_value == 0x1122334455667788
    assert message.signed_fixed_value == -123456
    assert message.signed_fixed_long_value == -987654321012
    assert message.boolean_value is True
    assert message.sample_value == base_pb2.SAMPLE_SECOND
    assert message.nested_value.value == -3


def test_decode_scalars_accepts_protobuf(protos):
    base_pb2, _ = protos

    message = base_pb2.Scalars(
        double_value=2.5,
        float_value=0.75,
        int_value=11,
        long_value=-1234567890123,
        uint_value=7,
        ulong_value=8,
        zigzag_value=-9,
        zigzag_long_value=-10,
        fixed_value=13,
        fixed_long_value=14,
        signed_fixed_value=-15,
        signed_fixed_long_value=-16,
        boolean_value=False,
    )
    message.sample_value = base_pb2.SAMPLE_FIRST
    message.nested_value.value = 21

    result = _run('decode', 'scalars', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert float(fields['double_value']) == 2.5
    assert float(fields['float_value']) == 0.75
    assert int(fields['int_value']) == 11
    assert int(fields['long_value']) == -1234567890123
    assert int(fields['uint_value']) == 7
    assert int(fields['ulong_value']) == 8
    assert int(fields['zigzag_value']) == -9
    assert int(fields['zigzag_long_value']) == -10
    assert int(fields['fixed_value']) == 13
    assert int(fields['fixed_long_value']) == 14
    assert int(fields['signed_fixed_value']) == -15
    assert int(fields['signed_fixed_long_value']) == -16
    assert fields['boolean_value'] == '0'
    assert int(fields['sample_value']) == 1
    assert int(fields['nested_value.value']) == 21


def test_encode_nested_matches_protobuf(protos):
    base_pb2, _ = protos

    result = _run('encode', 'nested')
    assert result.returncode == 0, result.stderr

    message = base_pb2.Nested.FromString(bytes.fromhex(result.stdout.strip()))
    assert message.value == -3


def test_encode_legacy_matches_protobuf(protos):
    _, legacy_pb2 = protos

    result = _run('encode', 'legacy')
    assert result.returncode == 0, result.stderr

    message = legacy_pb2.Legacy.FromString(bytes.fromhex(result.stdout.strip()))
    assert message.required_value == 11
    assert message.optional_value == -12


def test_decode_legacy_accepts_protobuf(protos):
    _, legacy_pb2 = protos

    message = legacy_pb2.Legacy(required_value=21, optional_value=22)
    result = _run('decode', 'legacy', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert int(fields['required_value']) == 21
    assert int(fields['optional_value']) == 22
    assert fields['has_required_value'] == '1'
