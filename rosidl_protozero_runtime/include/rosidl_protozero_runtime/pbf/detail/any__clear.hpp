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

#ifndef ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__CLEAR_HPP_
#define ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__CLEAR_HPP_

#include <rosidl_protozero_runtime/msg/detail/any__struct.hpp>

namespace rosidl_protozero_runtime::pbf {
    template<typename AllocatorT>
    void clear(rosidl_protozero_runtime::msg::Any_<AllocatorT> &dst) noexcept {
        dst.type_url.clear();
        dst.value.data.clear();
    }
} // namespace rosidl_protozero_runtime::pbf

#endif // ROSIDL_PROTOZERO_RUNTIME__PBF__DETAIL__ANY__CLEAR_HPP_
