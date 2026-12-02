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

#include <gtest/gtest.h>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include <rosidl_protozero/decode_status.hpp>
#include <rosidl_protozero/encode_status.hpp>
#include <rosidl_protozero_tests/pbf/uses_dep.hpp>

namespace {
    namespace msg = rosidl_protozero_tests::msg;
    namespace pbf = rosidl_protozero_tests::pbf;

    TEST(Import, RoundTripThroughDependencyType) {
        msg::UsesDep value;
        value.item.id = 7;
        value.item.name = "single";
        value.items.resize(2);
        value.items[0].id = -1;
        value.items[0].name = "first";
        value.items[1].id = 2;
        value.items[1].name = "second";
        value.mode.value = rosidl_protozero_tests_dep::msg::DepMode::DEP_MODE_ACTIVE;
        value.modes.resize(2);
        value.modes[0].value = rosidl_protozero_tests_dep::msg::DepMode::DEP_MODE_ACTIVE;
        value.modes[1].value = rosidl_protozero_tests_dep::msg::DepMode::DEP_MODE_UNKNOWN;

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::UsesDep> builder{buffer};
        ASSERT_TRUE(pbf::encode(value, builder));
        ASSERT_FALSE(buffer.empty());

        msg::UsesDep decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.item.id, 7);
        EXPECT_EQ(decoded.item.name, "single");
        ASSERT_EQ(decoded.items.size(), 2u);
        EXPECT_EQ(decoded.items[0].id, -1);
        EXPECT_EQ(decoded.items[0].name, "first");
        EXPECT_EQ(decoded.items[1].id, 2);
        EXPECT_EQ(decoded.items[1].name, "second");
        EXPECT_EQ(
            decoded.mode.value,
            rosidl_protozero_tests_dep::msg::DepMode::DEP_MODE_ACTIVE);
        ASSERT_EQ(decoded.modes.size(), 2u);
        EXPECT_EQ(
            decoded.modes[0].value,
            rosidl_protozero_tests_dep::msg::DepMode::DEP_MODE_ACTIVE);
        EXPECT_EQ(
            decoded.modes[1].value,
            rosidl_protozero_tests_dep::msg::DepMode::DEP_MODE_UNKNOWN);
    }

    TEST(Import, UndeclaredDependencyEnumValueIsReported) {
        msg::UsesDep value;
        value.mode.value = 999;

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::UsesDep> builder{buffer};
        auto const status = pbf::encode(value, builder);
        EXPECT_TRUE(status.has(rosidl_protozero::encode_status::invalid_enum_value));
        EXPECT_FALSE(status);

        msg::UsesDep decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));
        EXPECT_EQ(decoded.mode.value, 0u);
    }
} // namespace
