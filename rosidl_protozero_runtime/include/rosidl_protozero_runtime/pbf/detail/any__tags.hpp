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

#ifndef ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__TAGS_HPP_
#define ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__TAGS_HPP_

#include <string_view>

#include <protozero/types.hpp>

namespace rosidl_protozero_runtime::pbf {
    /// Field numbers of google.protobuf.Any.
    enum class Any : protozero::pbf_tag_type {
        type_url = 1,
        value = 2,
    };

    inline std::string_view field_name(Any field) noexcept {
        switch (field) {
            case Any::type_url:
                return "type_url";
            case Any::value:
                return "value";
            default:
                return "";
        }
    }
} // namespace rosidl_protozero_runtime::pbf

#endif // ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__TAGS_HPP_
