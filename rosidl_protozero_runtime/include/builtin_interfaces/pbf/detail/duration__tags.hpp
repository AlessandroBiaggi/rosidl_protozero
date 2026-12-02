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

#ifndef ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__TAGS__HPP_
#define ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__TAGS__HPP_

#include <string_view>

#include <protozero/types.hpp>

namespace builtin_interfaces::pbf {
    /// Field numbers of google.protobuf.Duration, which
    /// builtin_interfaces::msg::Duration stands in for.
    enum class Duration : protozero::pbf_tag_type {
        sec = 1,
        nanosec = 2,
    };

    /// The proto field name of `field`, for diagnostics.
    inline std::string_view field_name(Duration field) noexcept {
        switch (field) {
            case Duration::sec:
                return "sec";
            case Duration::nanosec:
                return "nanosec";
            default:
                return "";
        }
    }
} // namespace builtin_interfaces::pbf

#endif // ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__TAGS__HPP_
