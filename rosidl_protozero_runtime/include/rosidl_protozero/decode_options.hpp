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

#ifndef ROSIDL_PROTOZERO__DECODE_OPTIONS_HPP_
#define ROSIDL_PROTOZERO__DECODE_OPTIONS_HPP_

#include <cstdint>

namespace rosidl_protozero {
    /// Bounds applied while decoding untrusted input.
    ///
    /// The defaults are deliberately conservative and can be lowered or raised
    /// per call. A limit that is hit sets `decode_status::limit_exceeded` and
    /// leaves the destination partially filled, so check the status before using
    /// the message.
    struct decode_options {
        /// Maximum nesting level. The message passed to `decode()` is level 0, so
        /// 0 accepts that message and rejects every nested one.
        std::uint32_t max_depth = 64;

        /// Maximum number of elements one repeated field may hold. Checked before
        /// each append, so the decoded field never grows past this value.
        std::uint32_t max_elements = 1'000'000;

        /// Maximum payload size in bytes. Only checked at level 0; a nested view
        /// cannot be larger than the message that contains it.
        std::uint32_t max_bytes = 16U * 1024U * 1024U;

        /// Current nesting level, maintained by the decoder. Leave at 0.
        std::uint32_t depth = 0;

        /// The options for one level deeper.
        constexpr decode_options descend() const noexcept {
            decode_options next{*this};
            next.depth += 1;
            return next;
        }
    };
} // namespace rosidl_protozero

#endif // ROSIDL_PROTOZERO__DECODE_OPTIONS_HPP_
