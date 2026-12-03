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

#ifndef ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__DECODE_HPP_
#define ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__DECODE_HPP_

#include <cstdint>

#include <rosidl_protozero_runtime/msg/any.hpp>

#include <protozero/pbf_reader.hpp>
#include <protozero/types.hpp>

#include <rosidl_protozero/decode_options.hpp>
#include <rosidl_protozero/decode_status.hpp>
#include <rosidl_protozero_runtime/pbf/detail/any__tags.hpp>

namespace rosidl_protozero_runtime::pbf {
    template<typename AllocatorT>
    rosidl_protozero::decode_status decode(
        protozero::pbf_reader src,
        rosidl_protozero_runtime::msg::Any_<AllocatorT> &dst,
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
                    case protozero::tag_and_type(Any::type_url, protozero::pbf_wire_type::length_delimited): {
                        const auto data = src.get_view();
                        if (data.empty()) {
                            dst.type_url.clear();
                        } else {
                            dst.type_url.assign(data.data(), data.size());
                        }
                        break;
                    }
                    case protozero::tag_and_type(Any::value, protozero::pbf_wire_type::length_delimited): {
                        const auto data = src.get_view();
                        if (data.empty()) {
                            dst.value.data.clear();
                        } else {
                            dst.value.data.assign(
                                reinterpret_cast<std::uint8_t const *>(data.data()),
                                reinterpret_cast<std::uint8_t const *>(data.data()) + data.size());
                        }
                        break;
                    }
                    default: {
                        switch (static_cast<Any>(src.tag())) {
                            case Any::type_url:
                            case Any::value:
                                status.record(
                                    rosidl_protozero::decode_status::invalid_wire_type,
                                    src.tag(),
                                    options.depth,
                                    static_cast<std::uint32_t>(start - src.data().size()));
                                src.skip();
                                break;
                            default:
                                status |= rosidl_protozero::decode_status::unknown_fields;
                                src.skip();
                                break;
                        }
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

    template<typename AllocatorT>
    rosidl_protozero::decode_status decode(
        protozero::pbf_reader src,
        rosidl_protozero_runtime::msg::Any_<AllocatorT> &dst,
        const AllocatorT &alloc = AllocatorT()
    ) noexcept {
        return decode(src, dst, rosidl_protozero::decode_options{}, alloc);
    }
} // namespace rosidl_protozero_runtime::pbf

#endif // ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__DECODE_HPP_
