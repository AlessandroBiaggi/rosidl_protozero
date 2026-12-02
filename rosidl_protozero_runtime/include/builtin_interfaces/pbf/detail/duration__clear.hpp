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

#ifndef ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__CLEAR__HPP_
#define ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__CLEAR__HPP_

#include <builtin_interfaces/msg/detail/duration__struct.hpp>

namespace builtin_interfaces::pbf {
    /// Clears the state a decode() would otherwise merge into: presence flags,
    /// repeated fields and oneof discriminators, which go back to zero. A
    /// message-valued oneof member is replaced by a default-constructed value;
    /// other scalar values stay as they are.
    template<typename AllocatorT>
    void clear(builtin_interfaces::msg::Duration_<AllocatorT> &dst) noexcept {
        (void) dst;
    }
} // namespace builtin_interfaces::pbf

#endif // ROSIDL_PROTOZERO__BUILTIN_INTERFACES__PBF__DETAIL__DURATION__CLEAR__HPP_
