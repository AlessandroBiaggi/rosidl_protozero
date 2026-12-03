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

#ifndef ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__DECODE__HPP_
#define ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__DECODE__HPP_

#include <cstdint>
#include <limits>

#include <builtin_interfaces/msg/duration.hpp>

#include <protozero/pbf_reader.hpp>
#include <protozero/types.hpp>

#include <builtin_interfaces/pbf/detail/duration__tags.hpp>
#include <rosidl_protozero/decode_options.hpp>
#include <rosidl_protozero/decode_status.hpp>

namespace builtin_interfaces::pbf {
    template<typename AllocatorT>
    rosidl_protozero::decode_status decode(
        protozero::pbf_reader src,
        builtin_interfaces::msg::Duration_<AllocatorT> &dst,
        const rosidl_protozero::decode_options options,
        const AllocatorT & = AllocatorT()
    ) noexcept {
        rosidl_protozero::decode_status status{};
        if (options.depth > options.max_depth) {
            status.record(rosidl_protozero::decode_status::max_depth_exceeded, 0U, options.depth);
            return status;
        }
        if (options.depth == 0U && src.data().size() > options.max_bytes) {
            status.record(rosidl_protozero::decode_status::max_bytes_exceeded);
            return status;
        }
        const auto start = src.data().size();
        try {
            while (src.next()) {
                switch (src.tag_and_type()) {
                    case protozero::tag_and_type(Duration::sec, protozero::pbf_wire_type::varint): {
                        const auto raw = src.get_int64();
                        if (raw < std::numeric_limits<std::int32_t>::min() ||
                            raw > std::numeric_limits<std::int32_t>::max()) {
                            status.record(
                                rosidl_protozero::decode_status::invalid_scalar_value,
                                Duration::sec,
                                options.depth,
                                static_cast<std::uint32_t>(start - src.data().size()));
                        } else {
                            dst.sec = static_cast<std::int32_t>(raw);
                        }
                        break;
                    }
                    case protozero::tag_and_type(
                        Duration::nanosec, protozero::pbf_wire_type::varint): {
                        const auto raw = src.get_int64();
                        if (raw < 0 || raw > std::numeric_limits<std::uint32_t>::max()) {
                            status.record(
                                rosidl_protozero::decode_status::invalid_scalar_value,
                                Duration::nanosec,
                                options.depth,
                                static_cast<std::uint32_t>(start - src.data().size()));
                        } else {
                            dst.nanosec = static_cast<std::uint32_t>(raw);
                        }
                        break;
                    }
                    default: {
                        status |= rosidl_protozero::decode_status::unknown_fields;
                        src.skip();
                        break;
                    }
                }
            }
        } catch (...) {
            status.record(
                rosidl_protozero::decode_status::malformed_input,
                0,
                options.depth,
                static_cast<std::uint32_t>(start - src.data().size()));
        }
        return status;
    }

    /// Decode with the default options.
    template<typename AllocatorT>
    rosidl_protozero::decode_status decode(
        protozero::pbf_reader src,
        builtin_interfaces::msg::Duration_<AllocatorT> &dst,
        const AllocatorT &alloc = AllocatorT()
    ) noexcept {
        return decode(src, dst, rosidl_protozero::decode_options{}, alloc);
    }
} // namespace builtin_interfaces::pbf

#endif // ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__DECODE__HPP_
