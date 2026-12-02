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

#ifndef ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__CLEAR__HPP_
#define ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__CLEAR__HPP_

#include <std_msgs/msg/detail/empty__struct.hpp>

namespace std_msgs::pbf {
    /// Clears the state a decode() would otherwise merge into: presence flags,
    /// repeated fields and oneof discriminators, which go back to zero. A
    /// message-valued oneof member is replaced by a default-constructed value;
    /// other scalar values stay as they are.
    template<typename AllocatorT>
    void clear(std_msgs::msg::Empty_<AllocatorT> &dst) noexcept {
        (void) dst;
    }
} // namespace std_msgs::pbf

#endif // ROSIDL_PROTOZERO__STD_MSGS__PBF__DETAIL__EMPTY__CLEAR__HPP_
