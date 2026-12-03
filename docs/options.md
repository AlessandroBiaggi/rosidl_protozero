# Options

The extensions change the ROS side of an interface — the IDL types, the
presence flags and the constants — and never the protobuf wire format. A
message written by code generated with options is readable by any protobuf
implementation using the same `.proto`.

## Importing

`rosidl_protozero_adapter` installs its own copy at
`share/rosidl_protozero_adapter/proto/rosidl_protozero/options.proto` and puts
it on the import path, so a package only lists its own include directories:

```proto
syntax = "proto3";

import "rosidl_protozero/options.proto";
```

The extensions are `rosidl_field` on `google.protobuf.FieldOptions`,
`rosidl_enum` on `EnumOptions` and `rosidl_oneof` on `OneofOptions`; all three
are number 50000. They share one message, `RosidlProtozeroOptions`, with four
fields:

| field               | number | default                        | used by                        |
|---------------------|--------|--------------------------------|--------------------------------|
| `type`              | 50000  | `ROSIDL_TYPE_AUTO`             | all three                      |
| `optional`          | 50001  | `false`                        | `rosidl_field`, `rosidl_oneof` |
| `sequence_size`     | 50002  | `ROSIDL_SEQUENCE_DYNAMIC_SIZE` | `rosidl_field`                 |
| `sequence_capacity` | 50003  | `0`                            | `rosidl_field`                 |

`ROSIDL_TYPE_AUTO` means "not set" and only exists as the default; writing it
out explicitly is rejected like any other type the proto kind cannot take.

## `rosidl_field`

### `type`

Re-types a field. The wire encoding stays the one the `.proto` declares; the IDL
type, the C++ field type, and the range check in `encode()`/`decode()` change.

```proto
message Options {
  // int32 on the wire, int8 in ROS.
  int32 narrow_int = 1 [(rosidl_protozero.rosidl_field).type = ROSIDL_TYPE_INT8];
}
```

| proto kind                                                                     | accepted `type`                            |
|--------------------------------------------------------------------------------|--------------------------------------------|
| `float`, `double`                                                              | `FLOAT32`, `FLOAT64`                       |
| signed integers (`int32`, `int64`, `sint32`, `sint64`, `sfixed32`, `sfixed64`) | `INT8`, `INT16`, `INT32`, `INT64`          |
| unsigned integers (`uint32`, `uint64`, `fixed32`, `fixed64`)                   | `UINT8`, `UINT16`, `UINT32`, `UINT64`      |
| `bool`                                                                         | `BOOLEAN`                                  |
| `string`                                                                       | `STRING` (see the note on `WSTRING` below) |
| `enum`                                                                         | `INT8` … `INT64`, `UINT8` … `UINT64`       |
| `bytes`, message fields                                                        | none — generation stops with an error      |

A value outside the selected type is `invalid_scalar_value`: the field is
skipped on encode and reported on decode. The generated aliases reflect the
choice, e.g. `msg::Options::_narrow_int_type` is `std::int8_t`.

### `optional`

Adds the presence flag that a plain proto3 scalar does not have:

```proto
int32 present_int = 2 [(rosidl_protozero.rosidl_field).optional = true];
```

The IDL gets `boolean has_present_int;`. `encode()` writes the value only while
the flag is set; `decode()` sets the flag when the field appears. Decoding merges
into the destination, so an omitted field does not reset its flag. Call
`pbf::clear()` first when you need a clean decode.

Presence is decided per field kind:

| field                    | flag                         |
|--------------------------|------------------------------|
| proto2 `required`        | never; decode checks presence |
| proto2 `optional`        | always                       |
| proto3 `optional`        | always                       |
| member of a real `oneof` | never                        |
| repeated                 | none by default              |
| anything else singular   | only with `.optional = true` |

Proto2 `required` fields remain required on decode, but have no generated
presence flag and are always written by `encode()`. Explicit
`(rosidl_field).optional` settings do not change this; the adapter warns, and
the proto declaration wins. For proto2 `optional` fields, proto2 presence wins
over `.optional = false` without a warning.

An enum wrapper has no flag: `rosidl_enum.optional` has no effect.

### `sequence_size` and `sequence_capacity`

Select the IDL sequence bound for a repeated field:

```proto
repeated int32 bounded_ints = 3 [(rosidl_protozero.rosidl_field) = {
  sequence_size: ROSIDL_SEQUENCE_BOUNDED_SIZE
  sequence_capacity: 4
}];
```

| `sequence_size`                             | effect                                                                                        |
|---------------------------------------------|-----------------------------------------------------------------------------------------------|
| `ROSIDL_SEQUENCE_DYNAMIC_SIZE` (0, default) | `sequence<T>`, a resizeable container with no bound                                           |
| `ROSIDL_SEQUENCE_BOUNDED_SIZE` (2)          | `sequence<T, N>` with `N = sequence_capacity`; the C++ container reports `max_size() == N`    |
| `ROSIDL_SEQUENCE_FIXED_SIZE` (1)            | fixed array `T[N]`, with `N = sequence_capacity`; decoding requires exactly `N` elements |

`sequence_capacity` is required with `BOUNDED_SIZE` and `FIXED_SIZE`, and has
to be greater than zero. `BOUNDED_SIZE` without a capacity stops generation.
`FIXED_SIZE` decoding reports `size_insufficient` for fewer values and
`size_exceeded` for excess values.

## `rosidl_enum`

Re-types the enum wrapper. The default is `ROSIDL_TYPE_UINT32`, which cannot
hold a negative value:

```proto
// Negative values only fit a signed constant type, so the wrapper is int32.
enum Direction {
  option (rosidl_protozero.rosidl_enum).type = ROSIDL_TYPE_INT32;

  DIRECTION_UNKNOWN = 0;
  DIRECTION_UP = 1;
  DIRECTION_DOWN = -1;
}
```

The accepted types are the integer ones (`INT8` … `INT64`, `UINT8` … `UINT64`).
Every declared value has to fit the selected IDL type, because ROS emits one
constant per value; generation fails naming the offending values otherwise. The
wire type remains the protobuf varint (`int32`), so `encode()` and `decode()`
keep reading and writing `std::int32_t`.

Sequence options are rejected on an enum.

## `rosidl_oneof`

Re-types the `uint32` discriminator the adapter adds for a `oneof`:

```proto
oneof pick {
  option (rosidl_protozero.rosidl_oneof).type = ROSIDL_TYPE_UINT8;

  int32 number = 5;
  string name = 6;
}
```

The accepted types are again the integer ones, and the constants (`PICK__ONEOF__NUMBER`, `PICK__ONEOF__NAME`) are
emitted with that type.

The selected type has to hold every member field number, and no two numbers may
collide after narrowing: `1` and `257` both become `1` under `ROSIDL_TYPE_UINT8`.
Generation stops naming the message, the oneof, the member and its number
otherwise.

`.optional = true` adds a presence flag for the discriminator itself (`boolean has_pick;`); without it, an unset `oneof`
is simply a discriminator of
zero.

Sequence options are rejected on a `oneof`.

## Type names

`RosidlType` is shared by all three extensions:

| value                                      | IDL                | C++                              |
|--------------------------------------------|--------------------|----------------------------------|
| `ROSIDL_TYPE_BOOLEAN`                      | `boolean`          | `bool`                           |
| `ROSIDL_TYPE_FLOAT32`                      | `float`            | `float`                          |
| `ROSIDL_TYPE_FLOAT64`                      | `double`           | `double`                         |
| `ROSIDL_TYPE_INT8` … `ROSIDL_TYPE_INT64`   | `int8` … `int64`   | `std::int8_t` … `std::int64_t`   |
| `ROSIDL_TYPE_UINT8` … `ROSIDL_TYPE_UINT64` | `uint8` … `uint64` | `std::uint8_t` … `std::uint64_t` |
| `ROSIDL_TYPE_STRING`                       | `string`           | `std::string`                    |

`ROSIDL_TYPE_BYTE` and `ROSIDL_TYPE_CHAR` are declared in the enum but no proto
kind accepts them today. `ROSIDL_TYPE_WSTRING` is accepted for `string` fields,
but neither the generated code nor the tests cover a `wstring` field yet, so
`ROSIDL_TYPE_STRING` is the supported choice.

## Errors

Generation stops, naming the declaration, when:

- a `type` is used on a kind that cannot take it (a `bytes` or message field, or
  a float field re-typed as an integer);
- an enum value does not fit the selected enum type;
- a `BOUNDED_SIZE` sequence has no capacity or a capacity of zero;
- `FIXED_SIZE` is requested;
- sequence options are put on an enum or a `oneof`.
