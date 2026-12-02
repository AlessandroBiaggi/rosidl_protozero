# Failure reporting

`encode()` and `decode()` return a status type that carries a bitmask plus the
first failure, so a caller can tell *what* failed and *where* without
allocating, throwing, or depending on ROS.

## What the status carries

Both status types expose the same flag API — `has()`, `is_ok()`,
`operator bool`, `operator|`, `operator|=` and `to_string()` — and add a record
of the first failure:

```cpp
struct decode_status {
    struct failure {
        flags flag{ok};
        std::uint16_t depth{};   // nesting level, 0 at the top
        std::uint32_t field{};   // protobuf field number, 0 when unknown
        std::uint32_t offset{};  // approximate byte offset, 0 when unknown
    };

    constexpr failure first() const noexcept;
    friend std::ostream &operator<<(std::ostream &out, decode_status const &status);

    template<typename FieldT>
    constexpr void record(
        flags flag, FieldT field, std::uint32_t depth = 0, std::uint32_t offset = 0) noexcept;
};
```

`encode_status` has the same shape without `depth` and `offset`; its failures
are field rejections, not positions in a stream.

`record()` accepts any integral or enum for `field`, so generated code passes
its tag enum directly and no call site casts. The record itself stores the
number: a status is one type shared by every message, and a nested failure comes
from a different tag enum, so the type cannot survive the merge. `depth` names
the level that owns the number.

`first()` returns `{ok, 0, 0, 0}` for a clean status. `unknown_fields` is never
the first failure: it is not an error, and recording it would hide a later real
failure.

## Where the values come from

- **Field.** Field rejections in the generated encoders and decoders pass their
  own tag; a failure that is not tied to a field (`malformed_input`) records 0.
  `validate()` takes the tag, depth and offset as optional arguments, because
  the caller knows them and the nested enum does not.
- **Depth.** `decode()` takes a `decode_options` value whose `depth` is 0 at the
  API boundary. Every nested `decode()` call passes `options.descend()`, which
  increments `depth`, so a failure inside a submessage reports the level it
  happened at.
- **Offset.** `pbf_reader` has no absolute position; `src.data().size()` is what
  is left. Capturing that size at entry and subtracting the current size gives
  the offset into the current message, after the tag and value were read.
  Offsets are therefore approximate and relative to the message at `depth`. A
  nested reader sees only its own sub-view, which is why `depth` is needed to
  interpret the number.
- **Writer errors.** `writer_error` comes from `catch (...)`, so the underlying
  reason is not recoverable and the record has no field: the exception escapes
  the whole encode loop, not a single field's write.

## Rendering

```cpp
std::ostringstream text;
text << status;
std::string rendered = text.str();
```

`operator<<` lists the flags in bit order and then the first failure, skipping
zero parts: `unknown_fields|invalid_scalar_value at field 3, depth 1, byte 17`.
It formats the numbers by hand, so it does not depend on the locale or on an
allocator; the stream decides where the characters go and reports its own
failures.

To print a field name, use the tags header:

```cpp
pbf::field_name(static_cast<pbf::Robot>(failure.field));  // "speed"
```

`operator<<` stays independent of the generated headers, so a status can be
printed where no message header is included.

## Cost

- `sizeof(decode_status)` is 16 bytes and `sizeof(encode_status)` 12 on this
  ABI; a `static_assert` in each header caps both at 16.
- Error sites gain one predictable branch, taken only on failure.
- Header-only, no allocation, no logging dependency. The flag operations are
  `noexcept`; `operator<<` is not, since a stream may throw. `std::string`
  error text and storing `what()` from `catch (...)` were rejected: the first
  allocates inside `noexcept`, the second does not outlive the exception.

## Not implemented

- **Error sink.** A sink overload would let a caller see *every* failure and
  keep each level's tag type while it is still in scope. The first-failure
  record does not need it and the hot path stays branch-free without it.
- **Names in the status.** Storing a `char const *` would grow the record and
  tie it to static storage; `field_name()` already maps the number per level.
