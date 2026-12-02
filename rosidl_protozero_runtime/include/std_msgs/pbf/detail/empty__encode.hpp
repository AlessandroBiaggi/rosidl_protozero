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

#ifndef ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__ENCODE__HPP_
#define ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__ENCODE__HPP_

#include <std_msgs/msg/empty.hpp>

#include <protozero/basic_pbf_builder.hpp>

#include <rosidl_protozero/encode_status.hpp>

#include <std_msgs/pbf/detail/empty__tags.hpp>

namespace std_msgs::pbf {
    /// Encode `std_msgs::msg::Empty` as an empty google.protobuf.Empty payload.
    template<typename BufferT, typename AllocatorT>
    rosidl_protozero::encode_status encode(
        const std_msgs::msg::Empty_<AllocatorT> &,
        protozero::basic_pbf_builder<BufferT, Empty> &
    ) noexcept {
        return rosidl_protozero::encode_status::ok;
    }
} // namespace std_msgs::pbf

#endif // ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__ENCODE__HPP_
