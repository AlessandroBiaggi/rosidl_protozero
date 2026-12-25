# rosidl_protozero

[![CI](https://github.com/AlessandroBiaggi/rosidl_protozero/actions/workflows/ci.yml/badge.svg)](https://github.com/AlessandroBiaggi/rosidl_protozero/actions/workflows/ci.yml)

Define ROS 2 interfaces in Protobuf (`.proto`) and serialize them with
[Mapbox protozero](https://github.com/mapbox/protozero), the zero-copy
protobuf reader/writer used by Mapbox GL.

The adapter turns `.proto` files into `.idl` interfaces, so the usual ROS 2
code generators still produce the message types, type support and language
bindings. On top of those, a second generator emits `encode()`/`decode()`
functions that read and write the protobuf wire format directly, without
`google.protobuf` at runtime.

Repository: <https://github.com/AlessandroBiaggi/rosidl_protozero>

## Packages

| package                               | role                                                                                                    |
|---------------------------------------|---------------------------------------------------------------------------------------------------------|
| `rosidl_protozero_adapter`            | `.proto` → `.idl` translation, including the `proto2idl` CLI extension                                  |
| `rosidl_protozero_cmake`              | `rosidl_protozero_generate_interfaces()` and the CMake glue                                             |
| `rosidl_protozero_generator_cpp`      | generates the pbf `encode`/`decode`/`clear`/tag headers                                                 |
| `rosidl_protozero_pycommon`           | shared Python helpers (templates, filtering, naming)                                                    |
| `rosidl_protozero_runtime`            | header-only runtime: vendored protozero, `decode_status` and the codecs for the mapped well-known types |
| `rosidl_protozero_default_generators` | configuration package that pulls in the default protobuf generators                                     |
| `rosidl_protozero_tests`              | test material: the proto fixtures and the generated interfaces they exercise                            |
| `rosidl_protozero_tests_dep`          | test material: the dependency message imported by the test fixtures                                     |
| `rosidl_protozero_tests_pb`           | test material: a `.pb`-only package whose descriptor set is compiled at configure time                  |
| `rosidl_protozero_tests_consumer`     | example consumer of the installed `rosidl_protozero_tests` interfaces                                   |

## Documentation

- [API](docs/api.md): generated headers, `encode()`/`decode()`, status codes and
  the C++ shape of each protobuf kind, plus the schemas and generated names
  that are rejected ([rejected schemas](docs/api.md#rejected-schemas),
  [reserved names](docs/api.md#reserved-generated-names)) and how `.pb`
  [descriptor sets](docs/api.md#descriptor-sets) are passed.
- [Options](docs/options.md): `(rosidl_protozero.rosidl_field)`,
  `rosidl_enum` and `rosidl_oneof`.
- [Failure reporting](docs/failure-reporting.md): the status bitmask and the
  first-failure record that `encode()`/`decode()` return.
- [CI](docs/ci.md): the test matrix, the Docker image and running the
  workflow with `act`.
- [Todo](TODO.md): the remaining work, grouped into open
  items and what is already done.

## Building

```bash
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
colcon test
```

`protoc` and `python3-protobuf` have to be installed; the tests compare the
generated code against `google.protobuf` on every run. `colcon test` runs the
adapter unit tests plus the code generation, import, interop, filtering and
install-space consumer suites. The workspace has no lint stage: the ament lint
tests and the flake8/clang-format checks were removed because their rules
cannot be set from style files.

## Using it in a package

Finding the configuration package is enough: it brings in the ROS generators,
the CMake glue, the pbf code generator and the runtime headers. One package end
to end: the interface, the build wiring, and a program that encodes a message
and decodes it again.

`proto/robot.proto`:

```proto
syntax = "proto3";

import "google/protobuf/timestamp.proto";

message Pose {
  double x = 1;
  double y = 2;
}

message Robot {
  string name = 1;
  Pose pose = 2;
  repeated int32 sensor_ids = 3;
  google.protobuf.Timestamp last_seen = 4;
}
```

This yields the ROS message `my_pkg/msg/Robot` and the pbf header
`<my_pkg/pbf/robot.hpp>`. The package must join both groups, or CMake refuses
to generate interfaces:

```xml
<member_of_group>rosidl_interface_packages</member_of_group>
<member_of_group>rosidl_protozero_interface_packages</member_of_group>
```

```cmake
find_package(rosidl_protozero_default_generators REQUIRED)

rosidl_protozero_generate_interfaces(${PROJECT_NAME}
  "proto/robot.proto"
  INCLUDE_DIR_TUPLES "proto"
)
```

When a message imports another package's `.proto`, name that package in
`DEPENDENCIES`:

```cmake
find_package(rosidl_protozero_default_generators REQUIRED)

rosidl_protozero_generate_interfaces(${PROJECT_NAME}
  "proto/wrapper.proto"
  INCLUDE_DIR_TUPLES "proto"
  DEPENDENCIES rosidl_protozero_tests_dep
)
```

A pre-generated descriptor set works the same way, with no `INCLUDE_DIR_TUPLES`
and no `.proto` sources:

```cmake
rosidl_protozero_generate_interfaces(${PROJECT_NAME} "prebuilt.pb")
```

Generate it with `protoc --include_imports`; see
[descriptor sets](docs/api.md#descriptor-sets).

Python protobuf bindings are opt-in. Add `GENERATE_PYTHON` to
`rosidl_protozero_generate_interfaces()` to generate standard protoc-layout
bindings (`*_pb2.py`) for every explicit `.proto` or `.pb` input. Direct adapter
calls must pass `--python-output-dir` (or `python_output_dir`). Unless
`SKIP_INSTALL` is set, CMake installs the bindings on the Python path with
module paths preserved relative to the proto include root (`base.proto`
becomes `base_pb2.py`, `foo/bar.proto` becomes `foo/bar_pb2.py`).
`SKIP_INSTALL` suppresses installation only; requested bindings are still
generated in the build tree.
`MESSAGE_TUPLES` filters ROS IDL/C++ generation only; bindings cover the full
input files. The modules rely on Python 3 implicit namespace packages, so no
`__init__.py` is synthesized, and cross-package module-name collisions are the
proto author's responsibility. Imports other than `google/protobuf/*` must
resolve either to another input file of the same package or to a `*_pb2` module
exported by a package named in `DEPENDENCIES`, otherwise configure fails naming
the unresolved import.

Packages that install these generated Python modules should declare
`<exec_depend>python3-protobuf</exec_depend>` in `package.xml`. Import and
dependency validation runs only when Python binding generation is requested.

For self-contained `.pb` descriptor sets, descriptors outside
`google/protobuf/*`, `rosidl_protozero/options.proto`, and declared dependency
descriptors are treated as package-owned and receive `_pb2.py` modules. Only
descriptors provided by declared dependencies are excluded from generation.

Any executable that includes the generated headers links the ROS typesupport
and the pbf generator target, both through `rosidl_get_typesupport_target()`:

```cmake
rosidl_get_typesupport_target(cpp_typesupport_target ${PROJECT_NAME} rosidl_typesupport_cpp)
rosidl_get_typesupport_target(pbf_typesupport_target ${PROJECT_NAME} rosidl_protozero_generator_cpp)

add_executable(example src/example.cpp)
target_link_libraries(example
  "${cpp_typesupport_target}"
  "${pbf_typesupport_target}"
)
```

`src/example.cpp` fills the generated message, writes it with the pbf codecs and
reads it back:

```cpp
#include <cstdio>
#include <string>

#include <protozero/basic_pbf_builder.hpp>
// The std::string writer specialization.
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include <my_pkg/msg/robot.hpp>
#include <my_pkg/pbf/robot.hpp>

int main()
{
  my_pkg::msg::Robot robot;
  robot.name = "rover";
  robot.pose.x = 1.0;
  robot.pose.y = -2.5;
  robot.sensor_ids = {10, 20, 30};
  robot.last_seen.sec = 1700000000;

  std::string buffer;
  protozero::basic_pbf_builder<std::string, my_pkg::pbf::Robot> builder{buffer};
  if (!my_pkg::pbf::encode(robot, builder)) {
    return 1;  // encode_status::to_string() names the problem
  }

  protozero::pbf_reader reader{buffer.data(), buffer.size()};
  my_pkg::msg::Robot decoded;
  if (!my_pkg::pbf::decode(reader, decoded)) {
    return 1;  // decode_status::to_string() names the problem
  }

  std::printf("%s: %.1f, %.1f\n", decoded.name.c_str(), decoded.pose.x, decoded.pose.y);
  return 0;
}
```

Running it prints `rover: 1.0, -2.5`. The buffer holds plain protobuf bytes: any
protobuf implementation given `robot.proto` can read them, and the package needs
no `google.protobuf` at runtime.

An enum wrapper has no tag, so its two functions take different arguments: its
`encode()` appends a bare varint to a buffer and its `decode()` reads one from a
`protozero::data_view`. That asymmetry is forced by protozero. The builder only
writes tagged fields — `add_varint(uint64_t)` is private and the writer hides its
buffer — while `pbf_reader::get_enum()` reads only after a tag. Giving both the
same shape would mean dropping the builder for messages, which is what handles
submessage positions and rollback, so the wrapper keeps the pair of primitives
that can actually encode and decode an untagged varint.

`encode()` reports rejected fields as a bitmask (see
`rosidl_protozero/encode_status.hpp`): `invalid_enum_value`,
`invalid_scalar_value` and `writer_error`. Required fields have no presence flag
and are always written from their message value. A rejected field is left off
the wire while the rest of the message is still written, so check the status
before publishing the buffer.

`decode()` reports what happened as a bitmask (see
`rosidl_protozero/decode_status.hpp`): `unknown_fields` (a newer writer, not an
error), `missing_required`, `invalid_enum_value`, `invalid_scalar_value`,
`malformed_input` (truncated payload or bad wire type; the scan stops there),
`invalid_wire_type` (a declared tag in the wrong wire type),
`max_depth_exceeded`, `max_bytes_exceeded` and `size_exceeded` (a repeated field
hit its size limit). A repeated packable field accepts both the packed and the
unpacked form regardless of what the `.proto` declares. It takes
`rosidl_protozero::decode_options` to bound nesting, sequence growth and payload
size; see [decode limits](docs/api.md#decode-limits).

`decode()` merges into the destination the way protobuf specifies: scalars take
the later value, a singular message field is merged recursively, repeated
fields append, and fields the payload omits keep what they held. Call
`pbf::clear(value)` first when you want a clean read; it resets optional
presence flags, repeated fields, oneof discriminators and replaces each one's
message member.

## Supported protobuf subset

| protobuf                        | interface                                                                                                  |
|---------------------------------|------------------------------------------------------------------------------------------------------------|
| all scalar kinds                | the matching IDL scalar, with range checks on encode and decode                                            |
| `string`                        | `string`                                                                                                   |
| `bytes`                         | `rosidl_protozero_runtime/msg/Bytes` (`uint8[] data`), including each element of `repeated bytes`          |
| enums                           | ROS constants plus a `value` enum message, `uint32` by default                                             |
| nested messages                 | flattened message names                                                                                    |
| repeated scalars/enums          | proto3 packs by default; proto2 follows `[packed]`; decode accepts both forms                              |
| repeated strings/bytes/messages | `sequence<...>`                                                                                            |
| proto2 `required`               | no presence flag; required on decode, always written on encode                                            |
| proto2 and proto3 `optional`    | `boolean has_x`, so explicit zero values survive                                                           |
| `oneof`                         | a `uint32` discriminator plus one member field per alternative                                             |
| maps                            | `sequence<...Entry>`, ordered, duplicates preserved                                                        |
| `Timestamp`                     | `builtin_interfaces/msg/Time`                                                                              |
| `Duration`                      | `builtin_interfaces/msg/Duration`                                                                          |
| `Empty`                         | `std_msgs/msg/Empty`                                                                                       |
| `Any`                           | `rosidl_protozero_runtime/msg/Any` (`type_url` plus raw bytes in `value.data`)                             |

The mapped well-known types keep Google's field numbers and wire types, so a
payload written by `google.protobuf` is readable by the generated code and the
other way around. `Any` preserves its type URL and opaque serialized payload;
resolving or unpacking that payload is the consumer's responsibility. `Struct`,
`Value`, `ListValue`, `NullValue`, the
wrapper types (`Int32Value`, `StringValue`, ...) and `FieldMask` have no ROS
equivalent; the adapter rejects them with an explanation. Services, `extend`
blocks, proto2 field defaults and groups have no IDL mapping either, so the
adapter rejects them instead of dropping them, and it rejects two proto names
that flatten to the same struct name.

### Oneofs in detail

ROS IDL has no `oneof`, so the adapter emits the field number of the selected
member as a discriminator (`uint32 choice;`) next to the member fields. The
encoder writes only the selected member, the decoder sets the discriminator and
clears the other members, and the last member on the wire wins.

## CLI

```bash
ros2 run rosidl_protozero_adapter rosidl_protozero_adapter --help
```

The `proto2idl` entry point is registered as a `rosidl_cli` translate
extension (`proto` → `idl`). The CMake macro runs
`python3 -m rosidl_protozero_adapter` with a JSON arguments file, while the
installed `rosidl_protozero_adapter` script converts the `.proto` files it is
given on the command line.

## Limitations

- maps decode as ordered sequences, not hash maps: duplicate keys are kept in
  wire order while `google.protobuf` keeps the last value;
- a proto enum with negative values has no `uint32` constant to map to, so the
  adapter rejects it unless `(rosidl_protozero.rosidl_enum).type` selects a
  signed (or wider) type;
- ROS IDL enums are closed, so an unknown enum value is reported as
  `invalid_enum_value` on decode and keeps the zero value, while `encode()`
  reports the same `invalid_enum_value` and leaves that field off the wire;
- presence is tracked for proto2 `optional`, proto3 `optional` and
  `(rosidl_protozero.rosidl_field).optional` fields; a message field without a
  presence flag is always written;
- `google.protobuf.Timestamp`/`Duration` store int64 seconds, while the ROS
  messages hold int32 seconds: values outside that range are reported as
  `invalid_scalar_value` on decode, while on encode every ROS value already
  fits the int64 field;
- fixed-size (`ROSIDL_SEQUENCE_FIXED_SIZE`) sequences map to fixed arrays;
  decoding reports `size_insufficient` when too few values arrive and
  `size_exceeded` when too many arrive.

## License

Apache License 2.0, see [LICENSE](LICENSE). The vendored protozero copy keeps
its own license in `rosidl_protozero_runtime/protozero/LICENSE.md`.
