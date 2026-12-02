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

#ifndef ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__TIME__TAGS__HPP_
#define ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__TIME__TAGS__HPP_

#include <string_view>

#include <protozero/types.hpp>

namespace builtin_interfaces::pbf {
    /// Field numbers of google.protobuf.Timestamp, which
    /// builtin_interfaces::msg::Time stands in for. The wire types match, but
    /// protobuf stores int64 seconds while the ROS message only holds int32, so
    /// out-of-range values are reported instead of truncated.
    enum class Time : protozero::pbf_tag_type {
        sec = 1,
        nanosec = 2,
    };

    /// The proto field name of `field`, for diagnostics.
    inline std::string_view field_name(Time field) noexcept {
        switch (field) {
            case Time::sec:
                return "sec";
            case Time::nanosec:
                return "nanosec";
            default:
                return "";
        }
    }
} // namespace builtin_interfaces::pbf

#endif // ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__TIME__TAGS__HPP_
