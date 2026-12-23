# API

`rosidl_protozero_adapter` turns a `.proto` file into an `.idl`, so the ROS 2
code generators produce the usual `pkg::msg` types, type support and language
bindings. `rosidl_protozero_generator_cpp` adds the protobuf wire layer next to
them, in `pkg::pbf`.

## Headers

| header                                | content                                                                                                                             |
|---------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| `<pkg>/pbf/<name>.hpp`                | umbrella for one interface; includes the tags (messages) or values (enums) header, both directions and `clear()`                  |
| `<pkg>/pbf/detail/<name>__tags.hpp`   | messages only: `enum class <Struct> : protozero::pbf_tag_type`, one enumerator per field, plus `field_name()`                       |
| `<pkg>/pbf/detail/<name>__values.hpp` | enums only: the declared values, as an `enum class`                                                                                 |
| `<pkg>/pbf/detail/<name>__encode.hpp` | `is_declared()` (enums) and `encode()`                                                                                              |
| `<pkg>/pbf/detail/<name>__decode.hpp` | `validate()` (enums) and `decode()`                                                                                                 |
| `<pkg>/pbf/detail/<name>__clear.hpp`  | `clear()`; an enum wrapper is reset to its default value                                                                            |

`<name>` is the struct name in snake_case: `MapsByIdEntry` lives in
`pkg/pbf/maps_by_id_entry.hpp`. Nested proto messages are flattened into the
struct name — `message Maps { map<string, int32> by_name = 1; }` produces
`msg::MapsByNameEntry` — and a file-level `package` is prefixed onto every
name, so `package acme;` turns `Robot` into `msg::AcmeRobot`. Digits are kept:
`foo2` stays `foo2` and `foo_2` stays `foo_2`, so the two names remain distinct.

Including the umbrella header is enough; it brings in the status headers, the
tags (or values), both directions and `clear()`.

## Descriptor sets

`rosidl_protozero_generate_interfaces()` also accepts a pre-generated
`FileDescriptorSet` (`.pb`) instead of `.proto` sources:

```cmake
rosidl_protozero_generate_interfaces(${PROJECT_NAME} "prebuilt.pb")
```

The set must contain every file it references; generate it with
`protoc --include_imports`. A `.pb` package needs no `INCLUDE_DIR_TUPLES`: when
no include directory resolves a descriptor name, the adapter falls back to the
descriptor set's own location. Input `.pb` files and generated descriptor sets
are installed under `share/<package>`. Installed `.pkts` metadata has one
colon-separated row per message: `.pb` path relative to the package share
directory, fully qualified message name, regular IDL path relative to that
directory, and stamped IDL path relative to that directory. `.proto` and `.pb`
inputs can be mixed as long as an overlapping file has identical content;
differing copies stop generation.

Python protobuf binding generation is opt-in. Add `GENERATE_PYTHON` to
`rosidl_protozero_generate_interfaces()` to generate standard protoc-layout
bindings (`*_pb2.py`) for each explicit `.proto` or `.pb` input. Direct adapter
calls generate them only when `--python-output-dir` (or `python_output_dir`)
is supplied. Unless `SKIP_INSTALL` is set, CMake installs them under the Python
install directory with module paths preserved relative to the proto include
root. `SKIP_INSTALL` suppresses installation only; requested bindings are still
generated in the build tree. Imports must resolve to an input of the same
package or to a `*_pb2` module exported by a declared dependency;
cross-package module-name collisions are the proto author's responsibility.

Packages that install the generated modules should declare
`<exec_depend>python3-protobuf</exec_depend>`. Import/dependency validation runs
only when pb2 generation is requested, through either `GENERATE_PYTHON` in
CMake or the Python output argument in direct adapter calls.

For self-contained `.pb` descriptor sets, descriptors outside
`google/protobuf/*`, `rosidl_protozero/options.proto`, and declared dependency
descriptors are treated as package-owned and receive `_pb2.py` modules. Only
descriptors supplied by declared dependencies are excluded from generation.

## Messages

```cpp
template<typename BufferT, typename AllocatorT>
rosidl_protozero::encode_status encode(
  const pkg::msg::Robot_<AllocatorT> & src,
  protozero::basic_pbf_builder<BufferT, pkg::pbf::Robot> & dst) noexcept;

template<typename AllocatorT>
rosidl_protozero::decode_status decode(
  protozero::pbf_reader src,
  pkg::msg::Robot_<AllocatorT> & dst,
  const rosidl_protozero::decode_options options,
  const AllocatorT & alloc = AllocatorT()) noexcept;

template<typename AllocatorT>
rosidl_protozero::decode_status decode(
  protozero::pbf_reader src,
  pkg::msg::Robot_<AllocatorT> & dst,
  const AllocatorT & alloc = AllocatorT()) noexcept;  // default options

template<typename AllocatorT>
void clear(pkg::msg::Robot_<AllocatorT> & dst) noexcept;
```

- `pkg::msg::Robot` is the alias for `Robot_<std::allocator<void>>`; both
  template arguments are deduced, so the calls read `encode(value, builder)` and
  `decode(reader, value)`.
- The builder's second argument is the tags enum (here `pkg::pbf::Robot`), not
  the message type.
- `decode()` takes the reader **by value**: the caller's reader is not advanced,
  so the same buffer can be decoded twice. The reader has to cover exactly this
  message's payload; for a nested message that is the `data_view` returned by
  `get_message()`.
- `alloc` backs every sequence created while decoding, including nested ones.
- `options` bounds the scan; see [decode limits](#decode-limits). The overload
  without it uses the defaults, which is what a trusted producer can call.
- Neither function throws: failures come back in the status.
- `clear()` resets the state a merge would keep: every optional presence flag, every
  repeated field and each oneof discriminator, which goes back to zero. A
  message-valued oneof member is replaced by a default-constructed value;
  other scalar values stay as they are, so call it only when you mean to
  discard them too.

## Protobuf services

Each unary protobuf RPC method generates one ROS 2 service IDL under `srv/`.
Its service name flattens the protobuf package, service and method names
(`acme.Control.SetTarget` becomes `AcmeControlSetTarget`). Request and response
structs reuse the declared input and output message fields, with the ROS 2
`_Request` and `_Response` suffixes. Their referenced message types use the
generated `msg/` interfaces. Client- or server-streaming methods are rejected:
ROS 2 services have unary request/response semantics.

The protobuf request and response messages also receive the regular `msg/`
interfaces and pbf codecs.

## Enum wrappers

An enum has no message of its own on the wire, so its wrapper (`pkg::msg::Direction`, a struct with one `value` member
typed after the
`rosidl_enum` option, `uint32` by default) gets its own pair:

```cpp
template<typename BufferT, typename AllocatorT>
rosidl_protozero::encode_status encode(
  const pkg::msg::Direction_<AllocatorT> & src, BufferT & dst) noexcept;

template<typename AllocatorT>
rosidl_protozero::decode_status decode(
  protozero::data_view src, pkg::msg::Direction_<AllocatorT> & dst) noexcept;

template<typename AllocatorT>
bool is_declared(const pkg::msg::Direction_<AllocatorT> & src) noexcept;

template<typename AllocatorT, typename FieldT = std::uint32_t>
rosidl_protozero::decode_status validate(
  const std::int32_t raw_value, pkg::msg::Direction_<AllocatorT> & dst,
  const FieldT field = static_cast<FieldT>(0),
  const std::uint32_t depth = 0,
  const std::uint32_t offset = 0) noexcept;

template<typename AllocatorT>
void clear(pkg::msg::Direction_<AllocatorT> & dst) noexcept;
```

The shapes differ from a message because protozero has no builder path for an
untagged value: `encode()` appends one bare varint with
`protozero::add_varint_to_buffer()`, and `decode()` reads one with
`protozero::decode_varint()`. A `decode()` call consumes a single varint and
does not inspect bytes after it.

`is_declared()` is the closed-enum check the message encoder calls before writing
an enum field; `validate()` is the one the message decoder calls, and it assigns
`dst.value` when the value is declared. `clear()` puts the wrapper back to the
default value, the one a freshly constructed wrapper holds. All three are
generated for enums only. `pkg::pbf::Direction` (in `__values.hpp`) enumerates
the declared values and is what the generated switches use.

## Status codes

Both enums live in the header-only runtime,
`<rosidl_protozero/encode_status.hpp>` and
`<rosidl_protozero/decode_status.hpp>`; the umbrella headers include them.

`encode_status`:

| flag                   | value | meaning                                                                                   |
|------------------------|-------|-------------------------------------------------------------------------------------------|
| `ok`                   | 0     | every field was written                                                                   |
| `missing_required`     | 1     | reserved for compatibility; generated encoders always write proto2 `required` fields     |
| `invalid_enum_value`   | 2     | an enum field holds a value the proto does not declare; that field was left out           |
| `invalid_scalar_value` | 4     | a value does not fit the IDL type selected for it; that field was left out                |
| `writer_error`         | 8     | an exception escaped, for example a buffer that could not grow; the message is incomplete |

`decode_status`:

| flag                   | value | meaning                                                                         |
|------------------------|-------|---------------------------------------------------------------------------------|
| `ok`                   | 0     | every field was decoded and every required field was present                    |
| `unknown_fields`       | 1     | the payload carried at least one undeclared field; not an error                 |
| `malformed_input`      | 2     | truncated payload, unknown wire type or impossible length; the scan stops there |
| `invalid_wire_type`    | 4     | a declared tag used a wire type its `.proto` does not declare; the field is skipped |
| `invalid_scalar_value` | 8     | a value does not fit the IDL type selected for it                               |
| `invalid_enum_value`   | 16    | an enum field carried an undeclared value; the field keeps its zero value       |
| `missing_required`     | 32    | a proto2 `required` field was absent                                            |
| `max_depth_exceeded`   | 64    | nesting exceeded `decode_options::max_depth`                                   |
| `max_bytes_exceeded`   | 128   | top-level payload exceeded `decode_options::max_bytes`                         |
| `size_exceeded`        | 256   | a repeated field exceeded its configured or container size limit               |
| `size_insufficient`    | 512   | a fixed-size sequence had fewer elements than declared                         |

`encode_status` uses a private `value_type` bitmask (`std::uint8_t`); `decode_status`
uses `value_type` (`std::uint16_t`). Their `flags` enums hold the values above.
The operations are members: `operator|` and `operator|=`
(accepting another status or one `flags` value), `has(flag)`, `is_ok()`, `operator bool` (which returns `is_ok()`) and
`to_string()`. A default-constructed status is `ok`, and a single flag can be
returned directly, e.g. `return encode_status::missing_required;`. `to_string()`
names a single flag and returns `"multiple_errors"` when several are set.
`is_ok()` on a `decode_status` is true for `ok` and for `unknown_fields`
alone; on an `encode_status` it is true only for `ok`.

Each status also keeps the first failure:

```cpp
struct failure {
    flags flag;              // ok when nothing failed
    std::uint16_t depth;     // decode: nesting level, 0 at the top
    std::uint32_t field;     // protobuf field number, 0 when not field-specific
    std::uint32_t offset;    // decode: approximate byte offset, 0 when unknown
};
```

`first()` returns it. `record(flag, field, depth, offset)` adds a flag and
records it when it is the first failure; `field` may be the generated tag enum,
which is converted to its number. `unknown_fields` never becomes the first
failure, because it is not an error. `operator<<` streams the flags and the
first failure, e.g. `invalid_scalar_value at field 14, byte 2`, without
allocating: it writes through the stream, so `text << status` works for any
`std::ostream`, and a later stream error is the stream's to report.

The tags header turns a stored number back into a name:
`pbf::field_name(static_cast<pbf::Robot>(failure.field))`. A failure inside a
nested message keeps its own field number and `depth`; the enum type is erased by
then, so use `depth` to pick the schema level that owns the tag.

## Decode limits

`decode()` takes `rosidl_protozero::decode_options`; the umbrella headers include
`<rosidl_protozero/decode_options.hpp>`.

| member         | default    | meaning                                                                 |
|----------------|------------|-------------------------------------------------------------------------|
| `max_depth`    | 64         | nesting level accepted; the message passed in is level 0                 |
| `max_elements` | 1,000,000  | elements one repeated field may hold, checked before every append       |
| `max_bytes`    | 16 MiB     | payload size, checked only at level 0                                    |
| `depth`        | 0          | current level, maintained by the decoder; leave it alone                 |

Hitting `max_depth` sets `max_depth_exceeded`; hitting `max_bytes` sets
`max_bytes_exceeded`; hitting the repeated-field size bound sets `size_exceeded`.
Each leaves the destination partially filled. A repeated field stops at
`min(max_elements, container capacity)`:
`std::vector` reports a very large `max_size()`, while a bounded ROS sequence
reports its IDL capacity. At the bound the field stops growing and the rest of
that field's elements are skipped; the scan then continues with the next field,
so unrelated fields still decode. `max_bytes` rejects the whole call before any
field is visited. A rejected submessage is skipped without recursing. Depth is
carried in the failure record, so a nested failure is attributable to the level
it happened at.

## Wire behaviour

- The encoder writes every field unless presence is tracked for it (proto2
  `optional`, proto3 `optional` or `rosidl_field.optional`); a
  message-valued field is written even when it holds its zero value if it has no
  presence flag.
- Proto2 `required` fields have no message presence flag: `encode()` always
  writes their current value, while `decode()` reports `missing_required` when
  the field is absent from that payload.
- A rejected field is left off the wire while the rest of the message is
  written, so check `encode_status` before publishing the buffer.
- `decode()` merges into the destination the way protobuf specifies: scalars
  take the later value, a singular message field is merged recursively,
  repeated fields append, and fields the payload omits keep what they held.
  Call `clear()` first when you want a clean read.
- A field number the interface does not declare is skipped and reported as
  `unknown_fields`. A declared field whose wire type does not match the `.proto`
  is skipped and reported as `invalid_wire_type`, not `malformed_input`. A
  repeated packable field is the exception: the decoder accepts both the packed
  and the unpacked form regardless of what the `.proto` declares, as protobuf
  requires. The encoder still writes the declared form.
- `malformed_input` stops the scan; fields decoded before the failure are kept
  and later fields are not visited.
- Enums are closed in both directions: an undeclared value is
  `invalid_enum_value`, and `encode()` leaves the field off the wire.
- A singular message field that appears twice is merged the way protobuf
  specifies: scalars the second payload omits keep the first value, repeated
  fields append and presence from either payload survives. A `oneof` member on
  the wire sets the discriminator and clears the other members; the selected
  member is decoded like the field it is, so a message-valued member that
  appears twice merges the same way.
- For a `oneof`, the encoder writes only the member selected by the
  discriminator (nothing when the discriminator is zero), and the decoder sets
  the discriminator and clears the other members, so the last member on the wire
  wins.

## Generated C++ shapes

| proto                               | `pkg::msg`                                                                                                     |
|-------------------------------------|----------------------------------------------------------------------------------------------------------------|
| `double` / `float`                  | `double` / `float`                                                                                             |
| `int32`, `sint32`, `sfixed32`       | `std::int32_t`                                                                                                 |
| `int64`, `sint64`, `sfixed64`       | `std::int64_t`                                                                                                 |
| `uint32`, `fixed32`                 | `std::uint32_t`                                                                                                |
| `uint64`, `fixed64`                 | `std::uint64_t`                                                                                                |
| `bool`                              | `bool`                                                                                                         |
| `string`                            | `std::string`                                                                                                  |
| `bytes`                             | `rosidl_protozero_runtime::msg::Bytes`, with payload in `.data`                                                |
| `repeated bytes`                    | `std::vector<rosidl_protozero_runtime::msg::Bytes>`, one element per `bytes`                                  |
| `enum`                              | the wrapper, e.g. `msg::Color`, with the value in `.value`                                                     |
| `repeated scalar` / `repeated enum` | `std::vector<T>` / `std::vector<msg::Color>`                                                                   |
| `message`                           | the flattened `msg::Nested`                                                                                    |
| `map<K, V>`                         | `std::vector<msg::MapsByNameEntry>`, ordered, duplicates preserved                                             |
| `oneof x { ... }`                   | a discriminator `x` plus one field per member; the constants are `<ONEOF>__ONEOF__<MEMBER>` on `msg::<Struct>` |
| proto2 `optional`, proto3 `optional`              | `bool has_<field>` next to the value                                                   |

Every field also gets a `<FIELD>_NUMBER` constant on `msg::<Struct>`, which is
what the tag enumerators are initialised from. It is a `uint32` constant,
except for oneof members, whose type follows `rosidl_oneof.type`.
Re-typed fields keep the wire type in the encoder and decoder; only the ROS
side and the status checks change (see [options](options.md)).

## Rejected schemas

The adapter fails before writing any `.idl` when the generated interface would
be invalid. The checks cover every message in the descriptor set, including
messages that `MESSAGE_TUPLES` filters out of the generated headers.

- **Generated name collisions.** Two messages can flatten to the same struct
  name, or one message can flatten to another message's stamped wrapper
  (`Pose` and `PoseStamped`); both would write the same `.idl` path.
- **Member and constant collisions.** Inside one struct, `has_x` next to `x`, a
  oneof member next to a field, `<FIELD>_NUMBER` next to a field of the same
  name, or two enum values that snake-case to the same constant. `foo2` and
  `foo_2` are distinct; `Foo2` and `Foo_2` still flatten to the same struct
  name.
- **Singular recursion.** A message that reaches itself through singular
  message fields has no finite C++ value. `repeated Node` and
  `map<string, Node>` are fine because they are sequences.
- **Oneof discriminator overflow.** A member field number that does not fit the
  integer type selected by `rosidl_oneof.type`, or two member numbers that
  collide after narrowing.

## Reserved generated names

The generator adds names that do not appear in the `.proto`; a declaration
using them collides and is rejected. Reserved:

| context                 | name                                                                                              |
|-------------------------|---------------------------------------------------------------------------------------------------|
| every message           | `<Message>Stamped`, the generated stamped wrapper                                                 |
| stamped wrapper members | `header` and the snake-case message name (for `Pose`: `header` and `pose`)                        |
| message members         | `has_<field>` for fields with presence, and the oneof discriminator                               |
| message constants       | `<FIELD>_NUMBER`                                                                                  |
| oneof constants         | `<ONEOF>__ONEOF__<FIELD>`                                                                         |
| enum constants          | the snake-case uppercase form of every enum value                                                 |
| enum wrapper            | `value`                                                                                           |
| empty message           | `structure_needs_at_least_one_member`, the placeholder rosidl adds when a message has no fields   |

Every message also gets a `<Message>Stamped` wrapper with a `header` and the
wrapped value. There is no opt-out yet; the TODO tracks one.

C++ and IDL keywords are not validated here. A field named `delete` or `union`
still reaches `rosidl_generator_cpp` and fails there; rejecting keywords is
rosidl's responsibility, not the adapter's. It is listed in the TODO as a known
limitation.

## Well-known types

`google.protobuf.Timestamp`, `Duration`, `Empty` and `Any` map to existing ROS
messages and to encode/decode functions shipped by the runtime:

| proto                       | ROS message                                 | pbf header                                      |
|-----------------------------|---------------------------------------------|-------------------------------------------------|
| `google.protobuf.Timestamp` | `builtin_interfaces::msg::Time`             | `<builtin_interfaces/pbf/time.hpp>`             |
| `google.protobuf.Duration`  | `builtin_interfaces::msg::Duration`          | `<builtin_interfaces/pbf/duration.hpp>`        |
| `google.protobuf.Empty`     | `std_msgs::msg::Empty`                       | `<std_msgs/pbf/empty.hpp>`                      |
| `google.protobuf.Any`       | `rosidl_protozero_runtime::msg::Any`         | `<rosidl_protozero_runtime/pbf/any.hpp>`        |

They use google's field numbers and wire types, so a payload written by
`google.protobuf` round-trips. `Time` and `Duration` store `int32` seconds
while google stores `int64`: a google payload outside the `int32` range is
`invalid_scalar_value` on decode. On encode every ROS value already fits the
`int64` google field.

`Any` preserves `type_url` and opaque serialized bytes in `value.data`; resolving
or unpacking that payload remains the consumer's responsibility.

## Concurrency

The generated functions are free functions over the arguments passed in: no
globals, no caches. Distinct messages can be encoded or decoded concurrently;
a single `basic_pbf_builder` or `pbf_reader` cannot be shared, as with protozero
itself.
