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

#include <string>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include <rosidl_protozero_tests/msg/uses_dep.hpp>
#include <rosidl_protozero_tests/pbf/uses_dep.hpp>

int main()
{
  rosidl_protozero_tests::msg::UsesDep value;
  value.item.id = 7;
  value.item.name = "installed";

  std::string buffer;
  protozero::basic_pbf_builder<std::string, rosidl_protozero_tests::pbf::UsesDep> builder{buffer};
  if (!rosidl_protozero_tests::pbf::encode(value, builder)) {
    return 1;
  }

  protozero::pbf_reader reader{buffer.data(), buffer.size()};
  rosidl_protozero_tests::msg::UsesDep decoded;
  if (!rosidl_protozero_tests::pbf::decode(reader, decoded)) {
    return 2;
  }

  if (decoded.item.id != 7 || decoded.item.name != "installed") {
    return 3;
  }
  return 0;
}
