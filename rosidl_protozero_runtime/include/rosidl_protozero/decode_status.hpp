// Copyright 2026 Alessandro Biaggi
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#ifndef ROSIDL_PROTOZERO__DECODE_STATUS_HPP_
#define ROSIDL_PROTOZERO__DECODE_STATUS_HPP_

#include <cstddef>
#include <cstdint>
#include <ostream>
#include <string_view>

namespace rosidl_protozero {
    /// Outcome of decoding one message, as a set of flags.
    ///
    /// Several problems can occur while scanning the same payload, so the flags
    /// accumulate instead of stopping at the first one. `malformed_input` is the
    /// exception: it aborts the scan, because the remaining bytes cannot be
    /// framed reliably.
    struct decode_status {
        using value_type = std::uint16_t;

        /// The conditions a status can carry; `ok` is the absence of every flag.
        enum flags : value_type {
            /// The payload carried at least one field the interface does not declare.
            /// This is not an error: it is what a newer writer looks like to an older
            /// reader, so `operator bool` still returns true.
            ok = 0,
            unknown_fields = 1 << 0,
            /// The payload ended early, used an unknown wire type or declared an
            /// impossible length. Fields decoded before the failure are kept.
            malformed_input = 1 << 1,
            /// A declared tag arrived with a wire type other than the one its
            /// `.proto` declares, including the other packing form. The field is
            /// skipped and the scan continues.
            invalid_wire_type = 1 << 2,
            /// A numeric field carried a value that does not fit the IDL type selected
            /// for it (for example a `uint64` larger than `uint32`).
            invalid_scalar_value = 1 << 3,
            /// An enum field carried a value that the generated enum does not declare.
            /// The field keeps its zero value.
            invalid_enum_value = 1 << 4,
            /// A proto2 `required` field was absent from the payload.
            missing_required = 1 << 5,
            /// The nesting level exceeded `decode_options::max_depth`.
            max_depth_exceeded = 1 << 6,
            /// The top-level payload exceeded `decode_options::max_bytes`.
            max_bytes_exceeded = 1 << 7,
            /// A container or field exceeded its configured or representable size.
            size_exceeded = 1 << 8,
            /// A fixed-size sequence had fewer elements than its declared size.
            size_insufficient = 1 << 9,
        };

        /// The first problem the decode ran into.
        ///
        /// `field` is the protobuf field number, 0 when the failure is not tied to
        /// one. `depth` is the nesting level, 0 for the message being decoded.
        /// `offset` is the approximate byte offset into that message, 0 when unknown.
        /// `unknown_fields` alone never becomes the first failure: it is not an error.
        ///
        struct failure {
            flags flag{ok};
            std::uint16_t depth{};
            std::uint32_t field{};
            std::uint32_t offset{};
        };

        constexpr decode_status() noexcept = default;

        /// A status carrying exactly `flag`, so `return decode_status::ok;` works.
        constexpr decode_status(flags flag) noexcept
        : raw_(static_cast<value_type>(flag)),
          first_(is_failure(flag) ? failure{flag, 0, 0, 0} : failure{}) {
        }

        /// True when `flag` is part of this status.
        constexpr bool has(flags flag) const noexcept {
            return (raw_ & static_cast<value_type>(flag)) != 0;
        }

        /// True when the decoded message is usable, i.e. only `unknown_fields` may
        /// be set.
        constexpr bool is_ok() const noexcept {
            return raw_ == 0 || raw_ == static_cast<value_type>(unknown_fields);
        }

        constexpr operator bool() const noexcept {
            return is_ok();
        }

        /// The first failure, or a failure with `flag == ok` when the status is clean.
        constexpr failure first() const noexcept {
            return first_;
        }

        /// Add `flag` to this status and remember it as the first failure when it is
        /// one and nothing has failed yet. `field` may be the generated tag enum.
        constexpr void record(flags flag) noexcept {
            record(flag, 0U);
        }

        template<typename FieldT>
        constexpr void record(
            flags flag,
            FieldT field,
            std::uint32_t depth = 0,
            std::uint32_t offset = 0
        ) noexcept {
            raw_ = static_cast<value_type>(raw_ | static_cast<value_type>(flag));
            if (is_failure(flag) && !is_failure(first_.flag)) {
                first_ = failure{
                    flag,
                    static_cast<std::uint16_t>(depth),
                    static_cast<std::uint32_t>(field),
                    offset};
            }
        }

        constexpr decode_status operator|(decode_status other) const noexcept {
            decode_status result = *this;
            result |= other;
            return result;
        }

        constexpr decode_status operator|(flags flag) const noexcept {
            return *this | decode_status{flag};
        }

        constexpr decode_status &operator|=(decode_status other) noexcept {
            if (is_failure(other.first_.flag) && !is_failure(first_.flag)) {
                first_ = other.first_;
            }
            raw_ = static_cast<value_type>(raw_ | other.raw_);
            return *this;
        }

        constexpr decode_status &operator|=(flags flag) noexcept {
            record(flag);
            return *this;
        }

        /// A short name for this status: the name of the single flag it
        /// carries, "ok" when it carries none, or "multiple_errors" when
        /// several are set.
        constexpr std::string_view to_string() const noexcept {
            if (raw_ != 0U && (raw_ & static_cast<value_type>(raw_ - 1U)) != 0U) {
                return "multiple_errors";
            }
            return name_of(static_cast<flags>(raw_));
        }

        /// Writes "flag[|flag...]" plus "at field N, depth N, byte N" for the first
        /// failure, skipping the parts that are zero.
        friend std::ostream &operator<<(std::ostream &out, decode_status const &status);

    private:
        /// Whether `flag` is a problem worth remembering as the first failure.
        static constexpr bool is_failure(flags flag) noexcept {
            return flag != ok && flag != unknown_fields;
        }

        static constexpr std::string_view name_of(flags flag) noexcept {
            switch (flag) {
                case ok:
                    return "ok";
                case unknown_fields:
                    return "unknown_fields";
                case malformed_input:
                    return "malformed_input";
                case invalid_wire_type:
                    return "invalid_wire_type";
                case invalid_scalar_value:
                    return "invalid_scalar_value";
                case invalid_enum_value:
                    return "invalid_enum_value";
                case missing_required:
                    return "missing_required";
                case max_depth_exceeded:
                    return "max_depth_exceeded";
                case max_bytes_exceeded:
                    return "max_bytes_exceeded";
                case size_exceeded:
                    return "size_exceeded";
                case size_insufficient:
                    return "size_insufficient";
                default:
                    return "unknown";
            }
        }

        value_type raw_{};
        failure first_{};
    };

    inline std::ostream &operator<<(std::ostream &out, decode_status const &status) {
        auto put_char = [&out](char c) {
            out.put(c);
        };
        auto put = [&out](std::string_view value) {
            out.write(value.data(), static_cast<std::streamsize>(value.size()));
        };
        auto put_number = [&put_char](std::uint32_t value) {
            char digits[10];
            std::size_t count = 0;
            do {
                digits[count++] = static_cast<char>('0' + (value % 10U));
                value /= 10U;
            } while (value != 0U);
            while (count != 0U) {
                put_char(digits[--count]);
            }
        };

        if (status.raw_ == 0U) {
            put("ok");
        } else {
            bool written = false;
            for (decode_status::value_type bit = 1U;
                 bit != 0U;
                 bit = static_cast<decode_status::value_type>(bit << 1U))
            {
                if ((status.raw_ & bit) == 0U) {
                    continue;
                }
                if (written) {
                    put_char('|');
                }
                written = true;
                put(decode_status::name_of(static_cast<decode_status::flags>(bit)));
            }
        }

        decode_status::failure const bad = status.first_;
        if (decode_status::is_failure(bad.flag)) {
            if (bad.field != 0U) {
                put(" at field ");
                put_number(bad.field);
            }
            if (bad.depth != 0U) {
                put(", depth ");
                put_number(bad.depth);
            }
            if (bad.offset != 0U) {
                put(", byte ");
                put_number(bad.offset);
            }
        }
        return out;
    }

    static_assert(sizeof(decode_status) <= 16, "decode_status must stay small enough to return");
} // namespace rosidl_protozero

#endif // ROSIDL_PROTOZERO__DECODE_STATUS_HPP_
