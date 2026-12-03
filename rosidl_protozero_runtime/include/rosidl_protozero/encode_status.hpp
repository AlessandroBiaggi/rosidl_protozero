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

#ifndef ROSIDL_PROTOZERO__ENCODE_STATUS_HPP_
#define ROSIDL_PROTOZERO__ENCODE_STATUS_HPP_

#include <cstddef>
#include <cstdint>
#include <ostream>
#include <string_view>

namespace rosidl_protozero {
    /// Outcome of encoding one message, as a set of flags.
    ///
    /// Several fields can be rejected while writing the same message, so the flags
    /// accumulate. A rejected field is left off the wire while the rest of the
    /// message is still written, so the buffer is readable but incomplete: check
    /// `operator bool` before publishing it.
    struct encode_status {
        using value_type = std::uint8_t;

        /// The conditions a status can carry; `ok` is the absence of every flag.
        enum flags : value_type {
            ok = 0,
            /// Retained for source compatibility; generated encoders always write
            /// proto2 `required` fields and do not produce this status.
            missing_required = 1 << 0,
            /// An enum field held a value that the generated enum does not declare.
            /// The field was not written.
            invalid_enum_value = 1 << 1,
            /// A numeric field held a value that does not fit the IDL type selected for
            /// it (for example a `uint64` narrowed to `uint32`). The field was not
            /// written.
            invalid_scalar_value = 1 << 2,
            /// An exception escaped the writer, for example because the buffer could
            /// not grow. The message is incomplete.
            writer_error = 1 << 3,
        };

        /// The first field the encoder rejected, or `flag == ok` when it wrote
        /// everything. `field` is the protobuf field number, 0 when the failure is
        /// not tied to one (for example `writer_error`).
        ///
        struct failure {
            flags flag{ok};
            std::uint32_t field{};
        };

        constexpr encode_status() noexcept = default;

        /// A status carrying exactly `flag`, so `return encode_status::ok;` works.
        constexpr encode_status(flags flag) noexcept
        : raw_(static_cast<value_type>(flag)),
          first_(flag != ok ? failure{flag, 0} : failure{}) {
        }

        /// True when `flag` is part of this status.
        constexpr bool has(flags flag) const noexcept {
            return (raw_ & static_cast<value_type>(flag)) != 0;
        }

        /// True when the whole message was written.
        constexpr bool is_ok() const noexcept {
            return raw_ == 0;
        }

        constexpr operator bool() const noexcept {
            return is_ok();
        }

        /// The first rejected field, or a failure with `flag == ok` when the status
        /// is clean.
        constexpr failure first() const noexcept {
            return first_;
        }

        /// Add `flag` to this status and remember it as the first failure when it is
        /// one and nothing has failed yet. `field` may be the generated tag enum.
        constexpr void record(flags flag) noexcept {
            record(flag, 0U);
        }

        template<typename FieldT>
        constexpr void record(flags flag, FieldT field) noexcept {
            raw_ = static_cast<value_type>(raw_ | static_cast<value_type>(flag));
            if (flag != ok && first_.flag == ok) {
                first_ = failure{flag, static_cast<std::uint32_t>(field)};
            }
        }

        constexpr encode_status operator|(encode_status other) const noexcept {
            encode_status result = *this;
            result |= other;
            return result;
        }

        constexpr encode_status operator|(flags flag) const noexcept {
            return *this | encode_status{flag};
        }

        constexpr encode_status &operator|=(encode_status other) noexcept {
            if (other.first_.flag != ok && first_.flag == ok) {
                first_ = other.first_;
            }
            raw_ = static_cast<value_type>(raw_ | other.raw_);
            return *this;
        }

        constexpr encode_status &operator|=(flags flag) noexcept {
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

        /// Writes "flag[|flag...]" plus "at field N" for the first failure.
        friend std::ostream &operator<<(std::ostream &out, encode_status const &status);

    private:
        static constexpr std::string_view name_of(flags flag) noexcept {
            switch (flag) {
                case ok:
                    return "ok";
                case missing_required:
                    return "missing_required";
                case invalid_enum_value:
                    return "invalid_enum_value";
                case invalid_scalar_value:
                    return "invalid_scalar_value";
                case writer_error:
                    return "writer_error";
                default:
                    return "unknown";
            }
        }

        value_type raw_{};
        failure first_{};
    };

    inline std::ostream &operator<<(std::ostream &out, encode_status const &status) {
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
            for (encode_status::value_type bit = 1U;
                 bit != 0U;
                 bit = static_cast<encode_status::value_type>(bit << 1U))
            {
                if ((status.raw_ & bit) == 0U) {
                    continue;
                }
                if (written) {
                    put_char('|');
                }
                written = true;
                put(encode_status::name_of(static_cast<encode_status::flags>(bit)));
            }
        }

        encode_status::failure const bad = status.first_;
        if (bad.field != 0U) {
            put(" at field ");
            put_number(bad.field);
        }
        return out;
    }

    static_assert(sizeof(encode_status) <= 16, "encode_status must stay small enough to return");
} // namespace rosidl_protozero

#endif // ROSIDL_PROTOZERO__ENCODE_STATUS_HPP_
