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

#ifndef ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__ENCODE_HPP_
#define ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__ENCODE_HPP_

#include <cstdint>

#include <rosidl_protozero_runtime/msg/any.hpp>

#include <protozero/basic_pbf_builder.hpp>

#include <rosidl_protozero/encode_status.hpp>
#include <rosidl_protozero_runtime/pbf/detail/any__tags.hpp>

namespace rosidl_protozero_runtime::pbf {
    /// Encode a ROS Any as google.protobuf.Any.
    template<typename BufferT, typename AllocatorT>
    rosidl_protozero::encode_status encode(
        const rosidl_protozero_runtime::msg::Any_<AllocatorT> &src,
        protozero::basic_pbf_builder<BufferT, Any> &dst
    ) noexcept {
        rosidl_protozero::encode_status status{};
        try {
            dst.add_bytes(Any::type_url, src.type_url);
            dst.add_bytes(
                Any::value,
                protozero::data_view{
                    src.value.data.empty() ? "" :
                        reinterpret_cast<char const *>(src.value.data.data()),
                    src.value.data.size()});
        } catch (...) {
            status |= rosidl_protozero::encode_status::writer_error;
        }
        return status;
    }
} // namespace rosidl_protozero_runtime::pbf

#endif // ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__ENCODE_HPP_
