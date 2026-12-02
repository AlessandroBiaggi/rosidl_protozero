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

#ifndef ROSIDL_PROTOZERO_TESTS__SRC__CASES_HPP_
#define ROSIDL_PROTOZERO_TESTS__SRC__CASES_HPP_

#include <cstdint>
#include <iterator>
#include <string>

#include <rosidl_protozero_tests/pbf/collections.hpp>
#include <rosidl_protozero_tests/pbf/fixed_numbers.hpp>
#include <rosidl_protozero_tests/pbf/fixed_sequences.hpp>
#include <rosidl_protozero_tests/pbf/legacy.hpp>
#include <rosidl_protozero_tests/pbf/maps.hpp>
#include <rosidl_protozero_tests/pbf/options.hpp>
#include <rosidl_protozero_tests/pbf/presence.hpp>
#include <rosidl_protozero_tests/pbf/nested.hpp>
#include <rosidl_protozero_tests/pbf/scalars.hpp>

// Values shared by the gtest executable and the interop tool. They are
// deliberately non-default and exactly representable so that comparing them
// with google.protobuf is bit-for-bit.
namespace cases {
    namespace msg = rosidl_protozero_tests::msg;

    constexpr double kDoubleValue = 1.5;
    constexpr float kFloatValue = -2.25F;
    constexpr std::int32_t kIntValue = -7;
    constexpr std::int64_t kLongValue = 1234567890123LL;
    constexpr std::uint32_t kUintValue = 42U;
    constexpr std::uint64_t kUlongValue = 9876543210ULL;
    constexpr std::int32_t kZigzagValue = -100;
    constexpr std::int64_t kZigzagLongValue = -9000000000LL;
    constexpr std::uint32_t kFixedValue = 3735928559U;
    constexpr std::uint64_t kFixedLongValue = 0x1122334455667788ULL;
    constexpr std::int32_t kSignedFixedValue = -123456;
    constexpr std::int64_t kSignedFixedLongValue = -987654321012LL;
    constexpr std::uint32_t kSampleValue = 2U;
    constexpr std::int32_t kNestedValue = -3;
    constexpr std::int32_t kRequiredValue = 11;
    constexpr std::int32_t kOptionalValue = -12;
    constexpr std::int32_t kLegacyUnpackedNumbers[] = {5, -6, 70000};
    constexpr std::int32_t kLegacyPackedNumbers[] = {8, -9, 100000};
    constexpr char const *kTextValue = "hello protozero";
    constexpr std::uint8_t kBlobValue[] = {0x00, 0x01, 0x7F, 0xFF, 0x42};
    constexpr std::int32_t kPackedNumbers[] = {-1, 0, 1, 300, -70000};
    constexpr std::int32_t kUnpackedNumbers[] = {7, -7, 123456};
    constexpr std::uint32_t kColors[] = {1, 0, 2};
    constexpr std::uint32_t kUnpackedColors[] = {2, 0, 1};
    constexpr std::uint32_t kOneofNumber = 42;
    constexpr std::uint32_t kOneofColor = 2U;
    constexpr std::int32_t kStampSeconds = 1234567890;
    constexpr std::uint32_t kStampNanos = 42;
    constexpr std::int32_t kTimeoutSeconds = 5;
    constexpr std::uint32_t kTimeoutNanos = 500000000;
    constexpr char const *kMapNameA = "beta";
    constexpr char const *kMapNameB = "alpha";
    constexpr std::int32_t kMapNameAValue = 2;
    constexpr std::int32_t kMapNameBValue = 1;
    constexpr std::int32_t kMapIdA = 7;
    constexpr std::int32_t kMapIdB = -1;
    constexpr char const *kMapIdAValue = "seven";
    constexpr char const *kMapIdBValue = "minus";
    constexpr std::int8_t kNarrowInt = -42;
    constexpr std::int32_t kPresentInt = 7;
    constexpr std::int32_t kBoundedInts[] = {1, -2, 300, -40000};
    constexpr std::uint8_t kLevelHigh = 2;
    constexpr std::int32_t kDirectionDown = -1;
    constexpr std::int32_t kOptionsNumber = 9;

    inline msg::Nested make_nested() {
        msg::Nested value;
        value.value = kNestedValue;
        return value;
    }

    inline msg::Scalars make_scalars() {
        msg::Scalars value;
        value.double_value = kDoubleValue;
        value.float_value = kFloatValue;
        value.int_value = kIntValue;
        value.long_value = kLongValue;
        value.uint_value = kUintValue;
        value.ulong_value = kUlongValue;
        value.zigzag_value = kZigzagValue;
        value.zigzag_long_value = kZigzagLongValue;
        value.fixed_value = kFixedValue;
        value.fixed_long_value = kFixedLongValue;
        value.signed_fixed_value = kSignedFixedValue;
        value.signed_fixed_long_value = kSignedFixedLongValue;
        value.boolean_value = true;
        // 2 is SAMPLE_SECOND in proto/base.proto.
        value.sample_value.value = kSampleValue;
        value.nested_value = make_nested();
        return value;
    }

    inline msg::Presence make_presence() {
        // count is an explicit zero: it has to be distinguishable from absent.
        msg::Presence value;
        value.has_count = true;
        value.count = 0;
        value.stamp.sec = kStampSeconds;
        value.stamp.nanosec = kStampNanos;
        value.timeout.sec = kTimeoutSeconds;
        value.timeout.nanosec = kTimeoutNanos;
        return value;
    }

    inline msg::Maps make_maps() {
        msg::Maps value;
        value.by_name.resize(2);
        value.by_name[0].key = kMapNameA;
        value.by_name[0].value = kMapNameAValue;
        value.by_name[1].key = kMapNameB;
        value.by_name[1].value = kMapNameBValue;
        value.by_id.resize(2);
        value.by_id[0].key = kMapIdA;
        value.by_id[0].value = kMapIdAValue;
        value.by_id[1].key = kMapIdB;
        value.by_id[1].value = kMapIdBValue;
        return value;
    }

    inline msg::Collections make_collections() {
        msg::Collections value;
        value.text = kTextValue;
        value.blob.data.assign(std::begin(kBlobValue), std::end(kBlobValue));
        value.packed_numbers.assign(std::begin(kPackedNumbers), std::end(kPackedNumbers));
        value.unpacked_numbers.assign(std::begin(kUnpackedNumbers), std::end(kUnpackedNumbers));
        value.texts = {"alpha", "beta", ""};
        value.blobs.resize(2);
        value.blobs[0].data = {0x10, 0x20};
        value.blobs[1].data = {};
        value.items.resize(2);
        value.items[0].value = 11;
        value.items[1].value = -12;
        value.colors.resize(3);
        for (std::size_t i = 0; i < 3; ++i) {
            value.colors[i].value = kColors[i];
        }
        value.unpacked_colors.resize(3);
        for (std::size_t i = 0; i < 3; ++i) {
            value.unpacked_colors[i].value = kUnpackedColors[i];
        }
        value.choice = msg::Collections::NUMBER_NUMBER;
        value.number = kOneofNumber;
        return value;
    }

    // The oneof selects an enum member instead of a scalar or a message.
    inline msg::Collections make_collections_enum_oneof() {
        msg::Collections value;
        value.choice = msg::Collections::COLOR_NUMBER;
        // 2 is COLOR_BLUE in proto/collections.proto.
        value.color.value = kOneofColor;
        return value;
    }

    inline msg::Options make_options() {
        msg::Options value;
        value.narrow_int = kNarrowInt;
        value.has_present_int = true;
        value.present_int = kPresentInt;
        for (auto element: kBoundedInts) {
            value.bounded_ints.push_back(element);
        }
        // 2 is LEVEL_HIGH in proto/options.proto.
        value.level.value = kLevelHigh;
        // -1 is DIRECTION_DOWN: a negative value through a signed enum wrapper.
        value.direction.value = kDirectionDown;
        value.pick = msg::Options::PICK__ONEOF__NUMBER;
        value.number = kOptionsNumber;
        return value;
    }

    inline msg::Legacy make_legacy() {
        msg::Legacy value;
        value.has_required_value = true;
        value.required_value = kRequiredValue;
        value.optional_value = kOptionalValue;
        value.has_optional_value = true;
        value.unpacked_numbers.assign(
            std::begin(kLegacyUnpackedNumbers), std::end(kLegacyUnpackedNumbers));
        value.packed_numbers.assign(
            std::begin(kLegacyPackedNumbers), std::end(kLegacyPackedNumbers));
        return value;
    }
} // namespace cases

#endif // ROSIDL_PROTOZERO_TESTS__SRC__CASES_HPP_
