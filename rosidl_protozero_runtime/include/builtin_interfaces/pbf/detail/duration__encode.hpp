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

#ifndef ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__ENCODE__HPP_
#define ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__ENCODE__HPP_

#include <builtin_interfaces/msg/duration.hpp>

#include <protozero/basic_pbf_builder.hpp>

#include <rosidl_protozero/encode_status.hpp>

#include <builtin_interfaces/pbf/detail/duration__tags.hpp>

namespace builtin_interfaces::pbf {
    /// Encode `builtin_interfaces::msg::Duration` as a google.protobuf.Duration.
    template<typename BufferT, typename AllocatorT>
    rosidl_protozero::encode_status encode(
        const builtin_interfaces::msg::Duration_<AllocatorT> &src,
        protozero::basic_pbf_builder<BufferT, Duration> &dst
    ) noexcept {
        rosidl_protozero::encode_status status{};
        try {
            dst.add_int32(Duration::sec, src.sec);
            dst.add_uint32(Duration::nanosec, src.nanosec);
        } catch (...) {
            status |= rosidl_protozero::encode_status::writer_error;
        }
        return status;
    }
} // namespace builtin_interfaces::pbf

#endif // ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__ENCODE__HPP_
