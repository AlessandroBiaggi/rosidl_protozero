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

#ifndef ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__DECODE__HPP_
#define ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__DECODE__HPP_

#include <cstdint>

#include <std_msgs/msg/empty.hpp>

#include <protozero/pbf_reader.hpp>
#include <protozero/types.hpp>

#include <rosidl_protozero/decode_options.hpp>
#include <rosidl_protozero/decode_status.hpp>
#include <std_msgs/pbf/detail/empty__tags.hpp>

namespace std_msgs::pbf {
    template<typename AllocatorT>
    rosidl_protozero::decode_status decode(
        protozero::pbf_reader src,
        std_msgs::msg::Empty_<AllocatorT> &,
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
                // An empty message declares no field, so anything present is newer
                // than this interface.
                status |= rosidl_protozero::decode_status::unknown_fields;
                src.skip();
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
        std_msgs::msg::Empty_<AllocatorT> &dst,
        const AllocatorT &alloc = AllocatorT()
    ) noexcept {
        return decode(src, dst, rosidl_protozero::decode_options{}, alloc);
    }
} // namespace std_msgs::pbf

#endif // ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__DECODE__HPP_
