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


def _proto3_optional_flags():
    """protoc before 3.15 only accepts proto3 optional fields behind a flag."""
    version = subprocess.run(
        ['protoc', '--version'], capture_output=True, text=True, check=True,
    ).stdout.split()[-1]
    if tuple(int(part) for part in version.split('.')[:2]) < (3, 15):
        return ['--experimental_allow_proto3_optional']
    return []


@pytest.fixture(scope='session')
def protos():
    from ament_index_python import get_package_share_directory

    # options.proto imports the option definitions the adapter ships.
    options_dir = (
            pathlib.Path(get_package_share_directory('rosidl_protozero_adapter')) / 'proto')

    output_dir = tempfile.mkdtemp(prefix='rosidl_protozero_tests_')
    subprocess.run(
        [
            'protoc',
            *_proto3_optional_flags(),
            f'-I{PROTO_DIR}',
            f'-I{options_dir}',
            f'--python_out={output_dir}',
            'base.proto',
            'collections.proto',
            'legacy.proto',
            'maps.proto',
            'options.proto',
            'presence.proto',
            # Generate the option definitions too, so that the module the test
            # imports knows options.proto under the name the fixture imports.
            'rosidl_protozero/options.proto',
        ],
        check=True,
        capture_output=True,
    )

    sys.path.insert(0, output_dir)

    import base_pb2
    import legacy_pb2

    return base_pb2, legacy_pb2


def test_any_interoperates_with_google_protobuf():
    from google.protobuf.any_pb2 import Any

    encoded = _run('encode', 'any')
    assert encoded.returncode == 0, encoded.stderr
    decoded_by_protobuf = Any.FromString(bytes.fromhex(encoded.stdout.strip()))
    assert decoded_by_protobuf.type_url == 'type.example/custom.Payload'
    assert decoded_by_protobuf.value == b'\x00\x01payload\xff'

    protobuf_message = Any(
        type_url='custom+scheme://arbitrary/type.Name',
        value=b'\x00raw\xff',
    )
    decoded = _run('decode', 'any', protobuf_message.SerializeToString().hex())
    assert decoded.returncode == 0, decoded.stderr
    fields = _fields(decoded.stdout)
    assert fields['type_url'] == protobuf_message.type_url
    assert fields['value'] == protobuf_message.value.hex()


@pytest.fixture(scope='session')
def collections(protos):
    import collections_pb2

    return collections_pb2


@pytest.fixture(scope='session')
def presence(protos):
    import presence_pb2

    return presence_pb2


@pytest.fixture(scope='session')
def maps(protos):
    import maps_pb2

    return maps_pb2


@pytest.fixture(scope='session')
def options(protos):
    import options_pb2

    return options_pb2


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
    assert list(message.unpacked_numbers) == [5, -6, 70000]
    assert list(message.packed_numbers) == [8, -9, 100000]


def test_encode_collections_matches_protobuf(protos, collections):
    result = _run('encode', 'collections')
    assert result.returncode == 0, result.stderr

    message = collections.Collections.FromString(bytes.fromhex(result.stdout.strip()))
    assert message.text == 'hello protozero'
    assert message.blob == b'\x00\x01\x7f\xff\x42'
    assert list(message.packed_numbers) == [-1, 0, 1, 300, -70000]
    assert list(message.unpacked_numbers) == [7, -7, 123456]
    assert list(message.texts) == ['alpha', 'beta', '']
    assert list(message.blobs) == [b'\x10\x20', b'']
    assert [item.value for item in message.items] == [11, -12]
    assert list(message.colors) == [
        collections.COLOR_RED,
        collections.COLOR_UNKNOWN,
        collections.COLOR_BLUE,
    ]
    assert list(message.unpacked_colors) == [
        collections.COLOR_BLUE,
        collections.COLOR_UNKNOWN,
        collections.COLOR_RED,
    ]
    assert message.WhichOneof('choice') == 'number'
    assert message.number == 42


def test_decode_collections_accepts_protobuf(protos, collections):
    message = collections.Collections(
        text='from protobuf',
        blob=b'\xff\x00',
        packed_numbers=[5, -5],
        unpacked_numbers=[6, -6, 0],
        texts=['one', ''],
        blobs=[b'\x01', b'\x02\x03'],
        colors=[collections.COLOR_BLUE, collections.COLOR_RED],
        unpacked_colors=[collections.COLOR_BLUE, collections.COLOR_UNKNOWN],
        name='chosen',
    )
    message.items.add(value=31)
    message.items.add(value=-32)

    result = _run('decode', 'collections', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert fields['text'] == 'from protobuf'
    assert fields['blob'] == 'ff00'
    assert fields['packed_numbers'] == '5,-5'
    assert fields['unpacked_numbers'] == '6,-6,0'
    assert fields['texts'] == 'one,'
    assert fields['blobs'] == '01,0203'
    assert fields['items'] == '31,-32'
    assert fields['colors'] == '2,1'
    assert fields['unpacked_colors'] == '2,0'
    assert int(fields['choice']) == 10
    assert fields['name'] == 'chosen'
    # Members of the oneof that are not the selected one are cleared.
    assert int(fields['number']) == 0
    assert int(fields['item.value']) == 0


def test_decode_collections_oneof_last_member_wins(protos, collections):
    first = collections.Collections(number=7)
    second = collections.Collections(name='last')

    payload = first.SerializeToString() + second.SerializeToString()
    result = _run('decode', 'collections', payload.hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert int(fields['choice']) == 10
    assert fields['name'] == 'last'
    assert int(fields['number']) == 0


def test_encode_collections_oneof_enum_matches_protobuf(protos, collections):
    result = _run('encode', 'collections_enum_oneof')
    assert result.returncode == 0, result.stderr

    message = collections.Collections.FromString(bytes.fromhex(result.stdout.strip()))
    # The enum member keeps the wire tag of the field it stands for.
    assert message.WhichOneof('choice') == 'color'
    assert message.color == collections.COLOR_BLUE


def test_decode_collections_oneof_enum_accepts_protobuf(protos, collections):
    message = collections.Collections(color=collections.COLOR_RED)

    result = _run('decode', 'collections', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert int(fields['choice']) == 12  # COLOR_NUMBER
    assert int(fields['color']) == 1
    # Members of the oneof that are not the selected one are cleared.
    assert int(fields['number']) == 0
    assert fields['name'] == ''


def test_encode_presence_matches_protobuf(protos, presence):
    result = _run('encode', 'presence')
    assert result.returncode == 0, result.stderr

    message = presence.Presence.FromString(bytes.fromhex(result.stdout.strip()))
    # Explicit zero is distinguishable from absent.
    assert message.HasField('count')
    assert message.count == 0
    assert not message.HasField('label')

    # The well-known types keep google's field numbers and wire types.
    assert message.stamp.seconds == 1234567890
    assert message.stamp.nanos == 42
    assert message.timeout.seconds == 5
    assert message.timeout.nanos == 500000000


def test_encode_sparse_presence_writes_no_optional_field(protos, presence):
    result = _run('encode', 'presence_sparse')
    assert result.returncode == 0, result.stderr

    message = presence.Presence.FromString(bytes.fromhex(result.stdout.strip()))
    for field in ('count', 'label'):
        assert not message.HasField(field)


def test_decode_presence_accepts_protobuf(protos, presence):
    message = presence.Presence()
    message.count = 0
    message.stamp.seconds = 12
    message.stamp.nanos = 34
    message.timeout.seconds = -5
    message.timeout.nanos = 6

    result = _run('decode', 'presence', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert fields['status'] == 'ok'
    assert fields['has_count'] == '1'
    assert int(fields['count']) == 0
    assert fields['has_label'] == '0'
    assert int(fields['stamp.sec']) == 12
    assert int(fields['stamp.nanosec']) == 34
    assert int(fields['timeout.sec']) == -5
    assert int(fields['timeout.nanosec']) == 6


def test_maps_interop(protos, maps):
    result = _run('encode', 'maps')
    assert result.returncode == 0, result.stderr

    message = maps.Maps.FromString(bytes.fromhex(result.stdout.strip()))
    assert dict(message.by_name) == {'beta': 2, 'alpha': 1}
    assert dict(message.by_id) == {7: 'seven', -1: 'minus'}

    message = maps.Maps()
    message.by_name['only'] = 5
    message.by_id[3] = 'three'

    result = _run('decode', 'maps', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert fields['by_name'] == 'only:5'
    assert fields['by_id'] == '3:three'


def test_maps_duplicate_keys_keep_wire_order(protos, maps):
    first = maps.Maps()
    first.by_name['dup'] = 1
    second = maps.Maps()
    second.by_name['dup'] = 2

    # google.protobuf collapses duplicates to the last value; the generated
    # interface keeps both entries, in wire order.
    protobuf_message = maps.Maps.FromString(
        first.SerializeToString() + second.SerializeToString())
    assert dict(protobuf_message.by_name) == {'dup': 2}

    result = _run(
        'decode', 'maps',
        (first.SerializeToString() + second.SerializeToString()).hex())
    assert result.returncode == 0, result.stderr
    assert _fields(result.stdout)['by_name'] == 'dup:1,dup:2'


def test_encode_options_matches_protobuf(protos, options):
    result = _run('encode', 'options')
    assert result.returncode == 0, result.stderr

    message = options.Options.FromString(bytes.fromhex(result.stdout.strip()))
    # The options only re-type the ROS side, the wire values are the ones the
    # .proto declares.
    assert message.narrow_int == -42
    assert message.present_int == 7
    assert list(message.bounded_ints) == [1, -2, 300, -40000]
    assert message.level == options.LEVEL_HIGH
    # A negative enum value: the signed wrapper survives the varint encoding.
    assert message.direction == options.DIRECTION_DOWN
    assert message.WhichOneof('pick') == 'number'
    assert message.number == 9


def test_decode_options_accepts_protobuf(protos, options):
    message = options.Options(
        narrow_int=-5,
        bounded_ints=[4, 3, 2, 1],
        level=options.LEVEL_LOW,
        direction=options.DIRECTION_DOWN,
        name='chosen',
    )

    result = _run('decode', 'options', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert int(fields['narrow_int']) == -5
    # A plain proto3 scalar carries no presence, so the flag stays clear.
    assert fields['has_present_int'] == '0'
    assert int(fields['present_int']) == 0
    assert fields['bounded_ints'] == '4,3,2,1'
    assert int(fields['level']) == options.LEVEL_LOW
    assert int(fields['direction']) == -1
    assert int(fields['pick']) == 6  # NAME_NUMBER
    assert fields['name'] == 'chosen'
    assert int(fields['number']) == 0


def test_decode_options_keeps_explicit_scalar_presence(protos, options):
    message = options.Options(present_int=5)

    result = _run('decode', 'options', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert fields['has_present_int'] == '1'
    assert int(fields['present_int']) == 5


def test_decode_legacy_accepts_protobuf(protos):
    _, legacy_pb2 = protos

    message = legacy_pb2.Legacy(
        required_value=21,
        optional_value=22,
        unpacked_numbers=[3, -4],
        packed_numbers=[5, -6],
    )
    result = _run('decode', 'legacy', message.SerializeToString().hex())
    assert result.returncode == 0, result.stderr

    fields = _fields(result.stdout)
    assert int(fields['required_value']) == 21
    assert int(fields['optional_value']) == 22
    assert fields['has_required_value'] == '1'
    assert fields['unpacked_numbers'] == '3,-4'
    assert fields['packed_numbers'] == '5,-6'
