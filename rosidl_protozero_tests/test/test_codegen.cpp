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

#include <cstdint>
#include <memory>
#include <sstream>
#include <string>
#include <type_traits>

#include <gtest/gtest.h>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include <rosidl_protozero/decode_status.hpp>
#include <rosidl_protozero/encode_status.hpp>

#include <rosidl_protozero_tests/pbf/direction.hpp>
#include <rosidl_protozero_tests/pbf/any_cases.hpp>
#include <rosidl_protozero_runtime/pbf/any.hpp>

#include "cases.hpp"

namespace {
    namespace msg = rosidl_protozero_tests::msg;
    namespace pbf = rosidl_protozero_tests::pbf;

    template<typename MessageT, typename TagsT>
    std::string encode(MessageT const &value) {
        std::string buffer;
        protozero::basic_pbf_builder<std::string, TagsT> builder{buffer};
        EXPECT_TRUE(pbf::encode(value, builder));
        return buffer;
    }

    TEST(Codegen, ScalarsRoundTrip) {
        std::string const buffer = encode<msg::Scalars, pbf::Scalars>(cases::make_scalars());
        ASSERT_FALSE(buffer.empty());

        msg::Scalars decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_DOUBLE_EQ(decoded.double_value, cases::kDoubleValue);
        EXPECT_FLOAT_EQ(decoded.float_value, cases::kFloatValue);
        EXPECT_EQ(decoded.int_value, cases::kIntValue);
        EXPECT_EQ(decoded.long_value, cases::kLongValue);
        EXPECT_EQ(decoded.uint_value, cases::kUintValue);
        EXPECT_EQ(decoded.ulong_value, cases::kUlongValue);
        EXPECT_EQ(decoded.zigzag_value, cases::kZigzagValue);
        EXPECT_EQ(decoded.zigzag_long_value, cases::kZigzagLongValue);
        EXPECT_EQ(decoded.fixed_value, cases::kFixedValue);
        EXPECT_EQ(decoded.fixed_long_value, cases::kFixedLongValue);
        EXPECT_EQ(decoded.signed_fixed_value, cases::kSignedFixedValue);
        EXPECT_EQ(decoded.signed_fixed_long_value, cases::kSignedFixedLongValue);
        EXPECT_TRUE(decoded.boolean_value);
        EXPECT_EQ(decoded.sample_value.value, cases::kSampleValue);
        EXPECT_EQ(decoded.nested_value.value, cases::kNestedValue);
    }

    TEST(Codegen, NestedRoundTrip) {
        std::string const buffer = encode<msg::Nested, pbf::Nested>(cases::make_nested());

        msg::Nested decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.value, cases::kNestedValue);
    }

    TEST(Codegen, AnySupportsSingularRepeatedAndOneofFields) {
        msg::AnyCases source;
        source.item.type_url = "prefix/custom.Type";
        source.item.value.data = {0, 1, 0xff};
        source.items.emplace_back();
        source.items.back().type_url = "custom/Empty";
        source.items.emplace_back();
        source.items.back().value.data = {0x42};
        source.selection = msg::AnyCases::SELECTED_NUMBER;
        source.selected.type_url = "custom/Selected";
        source.selected.value.data = {0x10, 0x20};

        const auto buffer = encode<msg::AnyCases, pbf::AnyCases>(source);
        msg::AnyCases decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.item.type_url, source.item.type_url);
        EXPECT_EQ(decoded.item.value.data, source.item.value.data);
        ASSERT_EQ(decoded.items.size(), 2u);
        EXPECT_EQ(decoded.items[0].type_url, "custom/Empty");
        EXPECT_TRUE(decoded.items[0].value.data.empty());
        EXPECT_EQ(decoded.items[1].value.data, source.items[1].value.data);
        EXPECT_EQ(decoded.selection, static_cast<std::uint32_t>(msg::AnyCases::SELECTED_NUMBER));
        EXPECT_EQ(decoded.selected.type_url, source.selected.type_url);
        EXPECT_EQ(decoded.selected.value.data, source.selected.value.data);
    }

    TEST(Codegen, AnyEmptyAndOmittedFieldsDecode) {
        std::string empty;
        rosidl_protozero_runtime::msg::Any decoded;
        protozero::pbf_reader reader{empty.data(), empty.size()};
        EXPECT_TRUE(rosidl_protozero_runtime::pbf::decode(reader, decoded));
        EXPECT_TRUE(decoded.type_url.empty());
        EXPECT_TRUE(decoded.value.data.empty());

        std::string encoded;
        protozero::basic_pbf_builder<
            std::string, rosidl_protozero_runtime::pbf::Any> builder{encoded};
        EXPECT_TRUE(rosidl_protozero_runtime::pbf::encode(decoded, builder));
    }

    // decode() merges into the destination: scalars take the later value, repeated
    // fields append and fields the payload omits keep what they held.
    TEST(Codegen, RepeatedFieldAppendsAcrossDecodes) {
        msg::Collections first;
        first.packed_numbers.push_back(1);
        std::string const one = encode<msg::Collections, pbf::Collections>(first);

        msg::Collections second;
        second.packed_numbers.push_back(2);
        std::string const two = encode<msg::Collections, pbf::Collections>(second);

        msg::Collections decoded;
        protozero::pbf_reader first_reader{one.data(), one.size()};
        ASSERT_TRUE(pbf::decode(first_reader, decoded));
        protozero::pbf_reader second_reader{two.data(), two.size()};
        ASSERT_TRUE(pbf::decode(second_reader, decoded));

        ASSERT_EQ(decoded.packed_numbers.size(), 2u);
        EXPECT_EQ(decoded.packed_numbers[0], 1);
        EXPECT_EQ(decoded.packed_numbers[1], 2);
    }

    TEST(Codegen, ScalarTakesTheLaterValue) {
        std::string first{static_cast<char>(8), static_cast<char>(5)};
        std::string second{static_cast<char>(8), static_cast<char>(6)};

        msg::Nested decoded;
        protozero::pbf_reader first_reader{first.data(), first.size()};
        ASSERT_TRUE(pbf::decode(first_reader, decoded));
        protozero::pbf_reader second_reader{second.data(), second.size()};
        ASSERT_TRUE(pbf::decode(second_reader, decoded));

        EXPECT_EQ(decoded.value, 6);
    }

    TEST(Codegen, NestedMessageMergesRepeatedFields) {
        // Two occurrences of Scalars.nested_value: the second merges into the first.
        std::string bytes{
            static_cast<char>(122), static_cast<char>(5),
            static_cast<char>(8), static_cast<char>(5),
            static_cast<char>(18), static_cast<char>(1), static_cast<char>(1),
            static_cast<char>(122), static_cast<char>(5),
            static_cast<char>(8), static_cast<char>(6),
            static_cast<char>(18), static_cast<char>(1), static_cast<char>(2)};

        msg::Scalars decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.nested_value.value, 6);
        ASSERT_EQ(decoded.nested_value.extras.size(), 2u);
        EXPECT_EQ(decoded.nested_value.extras[0], 1);
        EXPECT_EQ(decoded.nested_value.extras[1], 2);
    }

    TEST(Codegen, MergeKeepsExistingPresenceAndRequiredField) {
        std::string empty;

        msg::Presence presence;
        presence.has_count = true;
        presence.count = 42;
        protozero::pbf_reader presence_reader{empty.data(), empty.size()};
        ASSERT_TRUE(pbf::decode(presence_reader, presence));
        EXPECT_TRUE(presence.has_count);
        EXPECT_EQ(presence.count, 42);

        msg::Legacy legacy;
        legacy.has_required_value = true;
        legacy.required_value = cases::kRequiredValue;
        protozero::pbf_reader legacy_reader{empty.data(), empty.size()};
        auto const status = pbf::decode(legacy_reader, legacy);
        EXPECT_FALSE(status.has(rosidl_protozero::decode_status::missing_required));
    }

    TEST(Codegen, ClearResetsPresenceAndRepeatedFields) {
        msg::Presence presence;
        presence.has_count = true;
        presence.has_label = true;
        presence.count = 42;

        pbf::clear(presence);

        EXPECT_FALSE(presence.has_count);
        EXPECT_FALSE(presence.has_label);
        EXPECT_EQ(presence.count, 42);

        msg::Collections collections;
        collections.packed_numbers.push_back(1);
        collections.texts.emplace_back("kept until clear");
        collections.choice = msg::Collections::ITEM_NUMBER;
        collections.item.value = 5;

        pbf::clear(collections);

        EXPECT_TRUE(collections.packed_numbers.empty());
        EXPECT_TRUE(collections.texts.empty());
        EXPECT_EQ(collections.choice, 0u);
        EXPECT_EQ(collections.item.value, 0);

        // An enum wrapper goes back to the value a fresh wrapper holds.
        msg::Direction direction;
        direction.value = cases::kDirectionDown;

        pbf::clear(direction);

        EXPECT_EQ(direction.value, 0);
    }

    TEST(Codegen, LegacyRoundTrip) {
        msg::Legacy source = cases::make_legacy();
        source.has_optional_value = true;
        source.has_optional_kind = true;
        source.optional_kind.value = 1;
        source.has_optional_nested = true;
        source.optional_nested.has_value = true;
        source.optional_nested.value = 17;
        source.has_optional_text = true;
        source.optional_text = "proto2";
        source.has_optional_blob = true;
        source.optional_blob.data = {0, 1, 0xff};
        std::string const buffer = encode<msg::Legacy, pbf::Legacy>(source);

        msg::Legacy decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_TRUE(decoded.has_required_value);
        EXPECT_EQ(decoded.required_value, cases::kRequiredValue);
        EXPECT_TRUE(decoded.has_optional_value);
        EXPECT_EQ(decoded.optional_value, cases::kOptionalValue);
        EXPECT_TRUE(decoded.has_optional_text);
        EXPECT_EQ(decoded.optional_text, "proto2");
        EXPECT_TRUE(decoded.has_optional_blob);
        EXPECT_EQ(decoded.optional_blob.data, source.optional_blob.data);
        EXPECT_TRUE(decoded.has_optional_kind);
        EXPECT_EQ(decoded.optional_kind.value, 1);
        EXPECT_TRUE(decoded.has_optional_nested);
        EXPECT_TRUE(decoded.optional_nested.has_value);
        EXPECT_EQ(decoded.optional_nested.value, 17);
    }

    TEST(Codegen, Proto2OptionalPreservesAbsentAndExplicitDefault) {
        msg::Legacy absent;
        absent.has_required_value = true;
        absent.required_value = cases::kRequiredValue;
        absent.optional_value = 42;
        const auto absent_buffer = encode<msg::Legacy, pbf::Legacy>(absent);

        msg::Legacy absent_decoded;
        protozero::pbf_reader absent_reader{absent_buffer.data(), absent_buffer.size()};
        ASSERT_TRUE(pbf::decode(absent_reader, absent_decoded));
        EXPECT_FALSE(absent_decoded.has_optional_value);
        EXPECT_EQ(absent_decoded.optional_value, 0);

        msg::Legacy present_default = absent;
        present_default.has_optional_value = true;
        present_default.optional_value = 0;
        const auto default_buffer = encode<msg::Legacy, pbf::Legacy>(present_default);

        msg::Legacy default_decoded;
        protozero::pbf_reader default_reader{default_buffer.data(), default_buffer.size()};
        ASSERT_TRUE(pbf::decode(default_reader, default_decoded));
        EXPECT_TRUE(default_decoded.has_optional_value);
        EXPECT_EQ(default_decoded.optional_value, 0);
    }

    TEST(Codegen, Proto2OptionalPresenceMergesAcrossDecodes) {
        msg::Legacy present;
        present.has_required_value = true;
        present.required_value = cases::kRequiredValue;
        present.has_optional_value = true;
        present.optional_value = 42;
        const auto present_buffer = encode<msg::Legacy, pbf::Legacy>(present);

        msg::Legacy absent;
        absent.has_required_value = true;
        absent.required_value = cases::kRequiredValue;
        const auto absent_buffer = encode<msg::Legacy, pbf::Legacy>(absent);

        msg::Legacy decoded;
        protozero::pbf_reader present_reader{present_buffer.data(), present_buffer.size()};
        ASSERT_TRUE(pbf::decode(present_reader, decoded));
        protozero::pbf_reader absent_reader{absent_buffer.data(), absent_buffer.size()};
        ASSERT_TRUE(pbf::decode(absent_reader, decoded));

        EXPECT_TRUE(decoded.has_optional_value);
        EXPECT_EQ(decoded.optional_value, 42);
    }

    TEST(Codegen, EmptyInputIsReportedAsMissingRequired) {
        std::string empty;
        protozero::pbf_reader reader{empty.data(), empty.size()};

        msg::Legacy decoded;
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::missing_required));
        EXPECT_FALSE(status.has(rosidl_protozero::decode_status::malformed_input));
        EXPECT_FALSE(decoded.has_required_value);
        EXPECT_EQ(decoded.required_value, 0);
    }

    TEST(Codegen, CollectionsRoundTrip) {
        std::string const buffer =
            encode<msg::Collections, pbf::Collections>(cases::make_collections());
        ASSERT_FALSE(buffer.empty());

        msg::Collections decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.text, cases::kTextValue);

        ASSERT_EQ(decoded.blob.data.size(), std::size(cases::kBlobValue));
        for (std::size_t i = 0; i < std::size(cases::kBlobValue); ++i) {
            EXPECT_EQ(decoded.blob.data[i], cases::kBlobValue[i]);
        }

        ASSERT_EQ(decoded.packed_numbers.size(), std::size(cases::kPackedNumbers));
        for (std::size_t i = 0; i < std::size(cases::kPackedNumbers); ++i) {
            EXPECT_EQ(decoded.packed_numbers[i], cases::kPackedNumbers[i]);
        }

        ASSERT_EQ(decoded.unpacked_numbers.size(), std::size(cases::kUnpackedNumbers));
        for (std::size_t i = 0; i < std::size(cases::kUnpackedNumbers); ++i) {
            EXPECT_EQ(decoded.unpacked_numbers[i], cases::kUnpackedNumbers[i]);
        }

        ASSERT_EQ(decoded.texts.size(), 3u);
        EXPECT_EQ(decoded.texts[0], "alpha");
        EXPECT_EQ(decoded.texts[1], "beta");
        EXPECT_TRUE(decoded.texts[2].empty());

        ASSERT_EQ(decoded.blobs.size(), 2u);
        ASSERT_EQ(decoded.blobs[0].data.size(), 2u);
        EXPECT_EQ(decoded.blobs[0].data[0], 0x10);
        EXPECT_EQ(decoded.blobs[0].data[1], 0x20);
        EXPECT_TRUE(decoded.blobs[1].data.empty());

        ASSERT_EQ(decoded.items.size(), 2u);
        EXPECT_EQ(decoded.items[0].value, 11);
        EXPECT_EQ(decoded.items[1].value, -12);

        ASSERT_EQ(decoded.colors.size(), 3u);
        for (std::size_t i = 0; i < std::size(cases::kColors); ++i) {
            EXPECT_EQ(decoded.colors[i].value, cases::kColors[i]);
        }

        EXPECT_EQ(decoded.choice, static_cast<std::uint32_t>(msg::Collections::NUMBER_NUMBER));
        EXPECT_EQ(decoded.number, cases::kOneofNumber);
        EXPECT_TRUE(decoded.name.empty());
    }

    TEST(Codegen, OneofLastMemberWinsAndClearsTheOthers) {
        msg::Collections first;
        first.choice = msg::Collections::NUMBER_NUMBER;
        first.number = 7;
        std::string bytes = encode<msg::Collections, pbf::Collections>(first);

        msg::Collections second;
        second.choice = msg::Collections::NAME_NUMBER;
        second.name = "last";
        bytes += encode<msg::Collections, pbf::Collections>(second);

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.choice, static_cast<std::uint32_t>(msg::Collections::NAME_NUMBER));
        EXPECT_EQ(decoded.name, "last");
        EXPECT_EQ(decoded.number, 0);
    }

    TEST(Codegen, OneofEnumMemberRoundTrip) {
        msg::Collections value;
        value.choice = msg::Collections::COLOR_NUMBER;
        value.color.value = cases::kOneofColor;

        std::string const buffer = encode<msg::Collections, pbf::Collections>(value);

        msg::Collections decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.choice, static_cast<std::uint32_t>(msg::Collections::COLOR_NUMBER));
        EXPECT_EQ(decoded.color.value, cases::kOneofColor);
        EXPECT_EQ(decoded.number, 0);
        EXPECT_TRUE(decoded.name.empty());
    }

    TEST(Codegen, OneofEnumMemberRejectsUndeclaredValue) {
        msg::Collections value;
        value.choice = msg::Collections::COLOR_NUMBER;
        value.color.value = 999;

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::Collections> builder{buffer};
        auto const encoded = pbf::encode(value, builder);
        EXPECT_TRUE(encoded.has(rosidl_protozero::encode_status::invalid_enum_value));

        msg::Collections decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));
        // The rejected member was not written, so the oneof stays unset.
        EXPECT_EQ(decoded.choice, 0u);
        EXPECT_EQ(decoded.color.value, 0u);
    }

    TEST(Codegen, ScalarFieldIsNotWrittenWhenFlagIsClear) {
        msg::Legacy value;
        value.optional_value = cases::kOptionalValue;
        value.has_optional_value = false;
        // has_required_value stays false, so the encoder must skip the field.

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::Legacy> builder{buffer};
        auto const encoded = pbf::encode(value, builder);
        // A skipped required field is reported; the rest of the message is written.
        EXPECT_TRUE(encoded.has(rosidl_protozero::encode_status::missing_required));

        msg::Legacy decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        auto const status = pbf::decode(reader, decoded);
        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::missing_required));
        EXPECT_FALSE(decoded.has_required_value);
        EXPECT_FALSE(decoded.has_optional_value);
        EXPECT_EQ(decoded.optional_value, 0);
    }

    TEST(Codegen, UnknownFieldIsSkippedAndReported) {
        std::string bytes = encode<msg::Nested, pbf::Nested>(cases::make_nested());
        // Field 15, varint, value 1: not part of Nested.
        bytes.push_back(static_cast<char>((15 << 3) | 0));
        bytes.push_back(static_cast<char>(1));

        msg::Nested decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::unknown_fields));
        // An unknown field is a newer writer, not a broken one.
        EXPECT_TRUE(status);
        EXPECT_EQ(decoded.value, cases::kNestedValue);
    }

    TEST(Codegen, TruncatedFieldIsReported) {
        // tag(text) + length 5 + only two payload bytes.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::TEXT_NUMBER << 3 | 2));
        bytes.push_back(static_cast<char>(5));
        bytes += "ab";

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::malformed_input));
        EXPECT_FALSE(status);
    }

    TEST(Codegen, DeclaredFieldWithWrongWireTypeIsReported) {
        // text is length-delimited; send it as a varint instead.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::TEXT_NUMBER << 3 | 0));
        bytes.push_back(static_cast<char>(1));

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::invalid_wire_type));
        EXPECT_FALSE(status.has(rosidl_protozero::decode_status::unknown_fields));
        EXPECT_FALSE(status);
    }

    TEST(Codegen, PackedFieldSentUnpackedIsAccepted) {
        // protobuf requires parsers to accept both encodings, whatever the
        // declaration says; a newer writer may drop the packed form.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::PACKED_NUMBERS_NUMBER << 3 | 0));
        bytes.push_back(static_cast<char>(1));

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status);
        ASSERT_EQ(decoded.packed_numbers.size(), 1u);
        EXPECT_EQ(decoded.packed_numbers[0], 1);
    }

    TEST(Codegen, UnpackedFieldSentPackedIsAccepted) {
        // unpacked_numbers is [packed = false]; a length-delimited run is the
        // other legal encoding and must decode too.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::UNPACKED_NUMBERS_NUMBER << 3 | 2));
        bytes.push_back(static_cast<char>(1));  // length
        bytes.push_back(static_cast<char>(7));  // element

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status);
        ASSERT_EQ(decoded.unpacked_numbers.size(), 1u);
        EXPECT_EQ(decoded.unpacked_numbers[0], 7);
    }

    TEST(Codegen, PackedEnumSentAsUnpackedElementsIsAccepted) {
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::COLORS_NUMBER << 3 | 0));
        bytes.push_back(static_cast<char>(2));  // COLOR_BLUE
        bytes.push_back(static_cast<char>(msg::Collections::COLORS_NUMBER << 3 | 0));
        bytes.push_back(static_cast<char>(1));  // COLOR_RED

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status);
        ASSERT_EQ(decoded.colors.size(), 2u);
        EXPECT_EQ(decoded.colors[0].value, 2u);
        EXPECT_EQ(decoded.colors[1].value, 1u);
    }

    TEST(Codegen, UnpackedEnumSentAsPackedRunIsAccepted) {
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::UNPACKED_COLORS_NUMBER << 3 | 2));
        bytes.push_back(static_cast<char>(2));  // length
        bytes.push_back(static_cast<char>(2));  // COLOR_BLUE
        bytes.push_back(static_cast<char>(1));  // COLOR_RED

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status);
        ASSERT_EQ(decoded.unpacked_colors.size(), 2u);
        EXPECT_EQ(decoded.unpacked_colors[0].value, 2u);
        EXPECT_EQ(decoded.unpacked_colors[1].value, 1u);
    }

    TEST(Codegen, RepeatedScalarWithUnknownWireTypeIsStillReported) {
        // packed_numbers is a varint field; fixed32 is neither encoding.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Collections::PACKED_NUMBERS_NUMBER << 3 | 5));
        bytes += std::string(4, '\0');

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::invalid_wire_type));
        EXPECT_FALSE(status);
    }

    TEST(Codegen, Proto2PackingFollowsTheDeclaration) {
        std::string const buffer = encode<msg::Legacy, pbf::Legacy>(cases::make_legacy());
        ASSERT_FALSE(buffer.empty());

        bool saw_unpacked = false;
        bool saw_packed = false;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        while (reader.next()) {
            if (reader.tag() == msg::Legacy::UNPACKED_NUMBERS_NUMBER) {
                EXPECT_EQ(reader.wire_type(), protozero::pbf_wire_type::varint);
                saw_unpacked = true;
            } else if (reader.tag() == msg::Legacy::PACKED_NUMBERS_NUMBER) {
                EXPECT_EQ(reader.wire_type(), protozero::pbf_wire_type::length_delimited);
                saw_packed = true;
            }
            reader.skip();
        }
        EXPECT_TRUE(saw_unpacked);
        EXPECT_TRUE(saw_packed);

        msg::Legacy decoded;
        protozero::pbf_reader decode_reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(decode_reader, decoded));
        ASSERT_EQ(decoded.unpacked_numbers.size(), 3u);
        ASSERT_EQ(decoded.packed_numbers.size(), 3u);
        for (std::size_t i = 0; i < 3; ++i) {
            EXPECT_EQ(decoded.unpacked_numbers[i], cases::kLegacyUnpackedNumbers[i]);
            EXPECT_EQ(decoded.packed_numbers[i], cases::kLegacyPackedNumbers[i]);
        }
    }

    TEST(Codegen, MissingRequiredFieldIsReported) {
        std::string empty;
        protozero::pbf_reader reader{empty.data(), empty.size()};

        msg::Legacy decoded;
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::missing_required));
        EXPECT_FALSE(status);
    }

    TEST(Codegen, InvalidEnumValueIsReported) {
        // sample_value = 999, which Color does not declare.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Scalars::SAMPLE_VALUE_NUMBER << 3 | 0));
        bytes.push_back(static_cast<char>(0xE7));
        bytes.push_back(static_cast<char>(0x07));

        msg::Scalars decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::invalid_enum_value));
        EXPECT_FALSE(status);
        // The field keeps a declared value instead of the invalid one.
        EXPECT_EQ(decoded.sample_value.value, 0u);
    }

    // The encoder is the mirror of decode(): a value the enum does not declare is
    // reported instead of being turned into a wire value.
    TEST(Codegen, EncodingUndeclaredEnumValueIsReported) {
        msg::Scalars value = cases::make_scalars();
        value.sample_value.value = 999;

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::Scalars> builder{buffer};
        auto const status = pbf::encode(value, builder);
        EXPECT_TRUE(status.has(rosidl_protozero::encode_status::invalid_enum_value));
        EXPECT_FALSE(status);

        msg::Scalars decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));
        // The other fields are still written, sample_value is left off the wire.
        EXPECT_EQ(decoded.int_value, cases::kIntValue);
        EXPECT_EQ(decoded.sample_value.value, 0u);
    }

    TEST(Codegen, EncodingUndeclaredRepeatedEnumValueIsReported) {
        msg::Collections value = cases::make_collections();
        value.colors[1].value = 999;

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::Collections> builder{buffer};
        auto const status = pbf::encode(value, builder);
        EXPECT_TRUE(status.has(rosidl_protozero::encode_status::invalid_enum_value));
        EXPECT_FALSE(status);

        msg::Collections decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));
        // The declared elements are still packed, the undeclared one is dropped.
        ASSERT_EQ(decoded.colors.size(), 2u);
        EXPECT_EQ(decoded.colors[0].value, cases::kColors[0]);
        EXPECT_EQ(decoded.colors[1].value, cases::kColors[2]);
    }

    // An invalid element is dropped, but it must not hide the valid elements
    // that follow it. Packed and unpacked repeated fields behave the same way.
    TEST(Codegen, UnpackedEncodingKeepsElementsAfterAnInvalidOne) {
        msg::Collections value;
        value.unpacked_colors.resize(3);
        value.unpacked_colors[0].value = 1;    // COLOR_RED
        value.unpacked_colors[1].value = 999;  // undeclared
        value.unpacked_colors[2].value = 2;    // COLOR_BLUE

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::Collections> builder{buffer};
        auto const status = pbf::encode(value, builder);
        EXPECT_TRUE(status.has(rosidl_protozero::encode_status::invalid_enum_value));
        EXPECT_FALSE(status);

        msg::Collections decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));
        ASSERT_EQ(decoded.unpacked_colors.size(), 2u);
        EXPECT_EQ(decoded.unpacked_colors[0].value, 1u);
        EXPECT_EQ(decoded.unpacked_colors[1].value, 2u);
    }

    // A re-typed enum is checked against the declared values too, not only against
    // the range of the ROS type it was narrowed to.
    TEST(Codegen, EncodingUndeclaredRetypedEnumValueIsReported) {
        msg::Options value = cases::make_options();
        value.level.value = 5;

        std::string buffer;
        protozero::basic_pbf_builder<std::string, pbf::Options> builder{buffer};
        auto const status = pbf::encode(value, builder);
        EXPECT_TRUE(status.has(rosidl_protozero::encode_status::invalid_enum_value));
        EXPECT_FALSE(status);
    }

    TEST(Codegen, StatusFlagsAccumulate) {
        // An empty Legacy payload misses its required field; add an unknown field.
        std::string bytes;
        bytes.push_back(static_cast<char>((15 << 3) | 0));
        bytes.push_back(static_cast<char>(1));

        msg::Legacy decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::missing_required));
        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::unknown_fields));
    }

    TEST(Codegen, StatusCombinesFlags) {
        rosidl_protozero::decode_status status{};
        EXPECT_TRUE(status);
        status |= rosidl_protozero::decode_status::unknown_fields;
        // An unknown field alone is what a newer writer looks like.
        EXPECT_TRUE(status);
        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::unknown_fields));

        status |= rosidl_protozero::decode_status::missing_required;
        EXPECT_FALSE(status);
        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::missing_required));
        EXPECT_EQ(status.to_string(), "multiple_errors");

        rosidl_protozero::encode_status encoded{};
        EXPECT_EQ(encoded.to_string(), "ok");
        encoded |= rosidl_protozero::encode_status::invalid_enum_value;
        encoded |= rosidl_protozero::encode_status::writer_error;
        EXPECT_FALSE(encoded);
        EXPECT_TRUE(encoded.has(rosidl_protozero::encode_status::writer_error));
        EXPECT_EQ(encoded.to_string(), "multiple_errors");
    }

    TEST(Codegen, FailureRecordsTheFieldAndOffset) {
        // sample_value = 999, which Sample does not declare.
        std::string bytes;
        bytes.push_back(static_cast<char>(msg::Scalars::SAMPLE_VALUE_NUMBER << 3 | 0));
        bytes.push_back(static_cast<char>(0xE7));
        bytes.push_back(static_cast<char>(0x07));

        msg::Scalars decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        auto const failure = status.first();
        EXPECT_EQ(failure.flag, rosidl_protozero::decode_status::invalid_enum_value);
        EXPECT_EQ(failure.field, msg::Scalars::SAMPLE_VALUE_NUMBER);
        EXPECT_EQ(failure.depth, 0u);
        EXPECT_GT(failure.offset, 0u);
        EXPECT_EQ(pbf::field_name(static_cast<pbf::Scalars>(failure.field)), "sample_value");
    }

    TEST(Codegen, FailureRecordsTheMissingRequiredField) {
        std::string empty;
        protozero::pbf_reader reader{empty.data(), empty.size()};

        msg::Legacy decoded;
        auto const status = pbf::decode(reader, decoded);

        auto const failure = status.first();
        EXPECT_EQ(failure.flag, rosidl_protozero::decode_status::missing_required);
        EXPECT_EQ(failure.field, msg::Legacy::REQUIRED_VALUE_NUMBER);
    }

    // A failure inside a nested message keeps that message's depth and field number.
    TEST(Codegen, FailureRecordsTheNestedDepth) {
        // Presence.stamp.sec carries an int64 that does not fit the ROS int32.
        std::string bytes;
        bytes.push_back(static_cast<char>((3 << 3) | 2)); // Presence.stamp, length-delimited
        bytes.push_back(static_cast<char>(6));
        bytes.push_back(static_cast<char>((1 << 3) | 0)); // Timestamp.sec, varint
        bytes.push_back(static_cast<char>(0x80));
        bytes.push_back(static_cast<char>(0x80));
        bytes.push_back(static_cast<char>(0x80));
        bytes.push_back(static_cast<char>(0x80));
        bytes.push_back(static_cast<char>(0x10)); // 2^32

        msg::Presence decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::invalid_scalar_value));
        auto const failure = status.first();
        EXPECT_EQ(failure.flag, rosidl_protozero::decode_status::invalid_scalar_value);
        EXPECT_EQ(failure.field, 1u); // google.protobuf.Timestamp.sec
        EXPECT_EQ(failure.depth, 1u);
    }

    TEST(Codegen, UnknownFieldsDoNotBecomeTheFirstFailure) {
        std::string bytes;
        bytes.push_back(static_cast<char>((15 << 3) | 0));
        bytes.push_back(static_cast<char>(1));

        msg::Nested decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::unknown_fields));
        EXPECT_EQ(status.first().flag, rosidl_protozero::decode_status::ok);
    }

    TEST(Codegen, StatusStreamNamesFlagsAndPosition) {
        rosidl_protozero::decode_status status{};
        status.record(rosidl_protozero::decode_status::invalid_scalar_value, 3u, 1u, 17u);
        status.record(rosidl_protozero::decode_status::unknown_fields);

        std::ostringstream text;
        text << status;
        EXPECT_EQ(text.str(), "unknown_fields|invalid_scalar_value at field 3, depth 1, byte 17");

        std::ostringstream ok_text;
        ok_text << rosidl_protozero::decode_status{};
        EXPECT_EQ(ok_text.str(), "ok");
        EXPECT_EQ(rosidl_protozero::decode_status{}.to_string(), "ok");
        EXPECT_EQ(
            rosidl_protozero::decode_status{
                rosidl_protozero::decode_status::size_insufficient}.to_string(),
            "size_insufficient");
        EXPECT_EQ(
            rosidl_protozero::decode_status{
                rosidl_protozero::decode_status::max_depth_exceeded}.to_string(),
            "max_depth_exceeded");
        EXPECT_EQ(
            rosidl_protozero::decode_status{
                rosidl_protozero::decode_status::max_bytes_exceeded}.to_string(),
            "max_bytes_exceeded");
        EXPECT_EQ(
            rosidl_protozero::decode_status{
                rosidl_protozero::decode_status::size_exceeded}.to_string(),
            "size_exceeded");
        rosidl_protozero::decode_status wide_status{};
        wide_status.record(rosidl_protozero::decode_status::max_bytes_exceeded);
        wide_status.record(rosidl_protozero::decode_status::size_insufficient);
        std::ostringstream wide_text;
        wide_text << wide_status;
        EXPECT_EQ(wide_text.str(), "size_insufficient|max_bytes_exceeded");

        rosidl_protozero::encode_status encoded{};
        encoded.record(
            rosidl_protozero::encode_status::invalid_enum_value, msg::Scalars::SAMPLE_VALUE_NUMBER);
        std::ostringstream encoded_text;
        encoded_text << encoded;
        EXPECT_EQ(encoded_text.str(), "invalid_enum_value at field 14");
        EXPECT_EQ(encoded.first().field, msg::Scalars::SAMPLE_VALUE_NUMBER);
    }

    TEST(Codegen, MaxDepthStopsNesting) {
        std::string const buffer = encode<msg::Presence, pbf::Presence>(cases::make_presence());

        msg::Presence decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        rosidl_protozero::decode_options options;
        options.max_depth = 0;
        auto const status = pbf::decode(reader, decoded, options, std::allocator<void>{});

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::max_depth_exceeded));
        auto const failure = status.first();
        EXPECT_EQ(failure.flag, rosidl_protozero::decode_status::max_depth_exceeded);
        EXPECT_EQ(failure.field, 0u);
        EXPECT_EQ(failure.depth, 1u);
        // The rejected submessage is left alone, the message is incomplete.
        EXPECT_EQ(decoded.stamp.sec, 0);
    }

    TEST(Codegen, MaxElementsStopsRepeatedGrowth) {
        std::string const buffer =
            encode<msg::Collections, pbf::Collections>(cases::make_collections());

        msg::Collections decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        rosidl_protozero::decode_options options;
        options.max_elements = 2;
        auto const status = pbf::decode(reader, decoded, options, std::allocator<void>{});

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        EXPECT_EQ(status.first().field, msg::Collections::PACKED_NUMBERS_NUMBER);
        EXPECT_EQ(decoded.packed_numbers.size(), 2u);
    }

    TEST(Codegen, BoundedSequenceStopsAtCapacityAndKeepsScanning) {
        // Options.bounded_ints has IDL capacity 4. Six packed elements, then a
        // later field: the sequence stops at 4 and level is still decoded.
        std::string bytes;
        bytes.push_back(static_cast<char>((3 << 3) | 2));
        bytes.push_back(static_cast<char>(6));
        for (char value = 1; value <= 6; ++value) {
            bytes.push_back(value);
        }
        bytes.push_back(static_cast<char>((4 << 3) | 0));
        bytes.push_back(static_cast<char>(1));  // LEVEL_LOW

        msg::Options decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        EXPECT_EQ(status.first().field, msg::Options::BOUNDED_INTS_NUMBER);
        ASSERT_EQ(decoded.bounded_ints.size(), 4u);
        EXPECT_EQ(decoded.bounded_ints[0], 1);
        EXPECT_EQ(decoded.bounded_ints[3], 4);
        EXPECT_EQ(decoded.level.value, 1u);
    }

    TEST(Codegen, BoundedSequenceUnpackedStopsAtCapacity) {
        std::string bytes;
        for (char value = 1; value <= 6; ++value) {
            bytes.push_back(static_cast<char>((3 << 3) | 0));
            bytes.push_back(value);
        }
        bytes.push_back(static_cast<char>((4 << 3) | 0));
        bytes.push_back(static_cast<char>(1));  // LEVEL_LOW

        msg::Options decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        ASSERT_EQ(decoded.bounded_ints.size(), 4u);
        EXPECT_EQ(decoded.bounded_ints[3], 4);
        EXPECT_EQ(decoded.level.value, 1u);
    }

    TEST(Codegen, MaxElementsCapsBelowContainerCapacity) {
        // Same payload, but the decode option is the lower bound.
        std::string bytes;
        bytes.push_back(static_cast<char>((3 << 3) | 2));
        bytes.push_back(static_cast<char>(6));
        for (char value = 1; value <= 6; ++value) {
            bytes.push_back(value);
        }
        bytes.push_back(static_cast<char>((4 << 3) | 0));
        bytes.push_back(static_cast<char>(1));  // LEVEL_LOW

        msg::Options decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        rosidl_protozero::decode_options options;
        options.max_elements = 2;
        auto const status = pbf::decode(reader, decoded, options, std::allocator<void>{});

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        ASSERT_EQ(decoded.bounded_ints.size(), 2u);
        EXPECT_EQ(decoded.level.value, 1u);
    }

    TEST(Codegen, InvalidElementBeforeTheBoundKeepsStatusRules) {
        // colors is packed; 99 is not a declared Color. With max_elements = 1
        // the invalid element is kept and the next one hits the bound.
        std::string bytes;
        bytes.push_back(static_cast<char>((8 << 3) | 2));
        bytes.push_back(static_cast<char>(4));
        bytes.push_back(static_cast<char>(99));
        bytes.push_back(static_cast<char>(1));
        bytes.push_back(static_cast<char>(2));
        bytes.push_back(static_cast<char>(1));

        msg::Collections decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        rosidl_protozero::decode_options options;
        options.max_elements = 1;
        auto const status = pbf::decode(reader, decoded, options, std::allocator<void>{});

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::invalid_enum_value));
        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        ASSERT_EQ(decoded.colors.size(), 1u);
        EXPECT_EQ(decoded.colors[0].value, 0u);
    }

    TEST(Codegen, MaxBytesRejectsThePayload) {
        std::string const buffer = encode<msg::Nested, pbf::Nested>(cases::make_nested());

        msg::Nested decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        rosidl_protozero::decode_options options;
        options.max_bytes = 1;
        auto const status = pbf::decode(reader, decoded, options, std::allocator<void>{});

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::max_bytes_exceeded));
        EXPECT_EQ(status.first().flag, rosidl_protozero::decode_status::max_bytes_exceeded);
        EXPECT_EQ(decoded.value, 0);
    }

    TEST(Codegen, PresenceRoundTrip) {
        std::string const buffer = encode<msg::Presence, pbf::Presence>(cases::make_presence());
        ASSERT_FALSE(buffer.empty());

        msg::Presence decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        // An explicit zero is present, an untouched field is not.
        EXPECT_TRUE(decoded.has_count);
        EXPECT_EQ(decoded.count, 0);
        EXPECT_FALSE(decoded.has_label);

        // Well-known types map to existing ROS messages with matching field numbers.
        EXPECT_EQ(decoded.stamp.sec, cases::kStampSeconds);
        EXPECT_EQ(decoded.stamp.nanosec, cases::kStampNanos);
        EXPECT_EQ(decoded.timeout.sec, cases::kTimeoutSeconds);
        EXPECT_EQ(decoded.timeout.nanosec, cases::kTimeoutNanos);
    }

    TEST(Codegen, EmptyPayloadKeepsExistingPresence) {
        // Presence is only tracked for proto3 `optional` fields; message fields are
        // always written by the encoder, even when they hold their zero value.
        // decode() merges, so an empty payload clears nothing.
        std::string const buffer = encode<msg::Presence, pbf::Presence>(msg::Presence{});

        msg::Presence decoded;
        decoded.has_count = true;
        decoded.count = 42;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_TRUE(decoded.has_count);
        EXPECT_EQ(decoded.count, 42);
        EXPECT_EQ(decoded.stamp.sec, 0);
        EXPECT_EQ(decoded.timeout.sec, 0);
    }

    TEST(Codegen, MapsRoundTrip) {
        std::string const buffer = encode<msg::Maps, pbf::Maps>(cases::make_maps());
        ASSERT_FALSE(buffer.empty());

        msg::Maps decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        ASSERT_EQ(decoded.by_name.size(), 2u);
        EXPECT_EQ(decoded.by_name[0].key, cases::kMapNameA);
        EXPECT_EQ(decoded.by_name[0].value, cases::kMapNameAValue);
        EXPECT_EQ(decoded.by_name[1].key, cases::kMapNameB);
        EXPECT_EQ(decoded.by_name[1].value, cases::kMapNameBValue);

        ASSERT_EQ(decoded.by_id.size(), 2u);
        EXPECT_EQ(decoded.by_id[0].key, cases::kMapIdA);
        EXPECT_EQ(decoded.by_id[0].value, cases::kMapIdAValue);
        EXPECT_EQ(decoded.by_id[1].key, cases::kMapIdB);
        EXPECT_EQ(decoded.by_id[1].value, cases::kMapIdBValue);
    }

    // The options re-type the ROS side of the interface; the wire format stays the
    // protobuf one, so these fields are read and written like the protos declare
    // them (int32, int32, repeated int32, enum, int32/string).
    TEST(Codegen, OptionsUseTheRequestedTypes) {
        static_assert(
            std::is_same<msg::Options::_narrow_int_type, std::int8_t>::value,
            "rosidl_field must re-type the field");
        static_assert(
            std::is_same<msg::Options::_pick_type, std::uint8_t>::value,
            "rosidl_oneof must re-type the discriminator");
        static_assert(
            std::is_same<msg::Level::_value_type, std::uint8_t>::value,
            "rosidl_enum must re-type the enum wrapper");
        static_assert(
            std::is_same<msg::Direction::_value_type, std::int32_t>::value,
            "rosidl_enum must allow a signed wrapper");

        msg::Options value = cases::make_options();
        EXPECT_EQ(value.bounded_ints.max_size(), std::size(cases::kBoundedInts));
    }

    TEST(Codegen, OptionsRoundTrip) {
        std::string const buffer = encode<msg::Options, pbf::Options>(cases::make_options());
        ASSERT_FALSE(buffer.empty());

        msg::Options decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.narrow_int, cases::kNarrowInt);

        EXPECT_TRUE(decoded.has_present_int);
        EXPECT_EQ(decoded.present_int, cases::kPresentInt);

        ASSERT_EQ(decoded.bounded_ints.size(), std::size(cases::kBoundedInts));
        for (std::size_t i = 0; i < std::size(cases::kBoundedInts); ++i) {
            EXPECT_EQ(decoded.bounded_ints[i], cases::kBoundedInts[i]);
        }

        EXPECT_EQ(decoded.level.value, cases::kLevelHigh);
        EXPECT_EQ(decoded.direction.value, cases::kDirectionDown);

        EXPECT_EQ(decoded.pick, msg::Options::PICK__ONEOF__NUMBER);
        EXPECT_EQ(decoded.number, cases::kOptionsNumber);
        EXPECT_TRUE(decoded.name.empty());
    }

    TEST(Codegen, FixedSequencesRoundTrip) {
        msg::FixedSequences value;
        value.numbers = {17, -4};
        value.unpacked_numbers = {6, 9};
        value.texts = {"first", "second"};
        value.blobs[0].data = {0x10, 0x20};
        value.blobs[1].data = {0x30};
        value.levels[0].value = 1;
        value.levels[1].value = 2;
        value.items[0].value = 31;
        value.items[1].value = -32;

        auto const buffer = encode<msg::FixedSequences, pbf::FixedSequences>(value);
        msg::FixedSequences decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.numbers, value.numbers);
        EXPECT_EQ(decoded.unpacked_numbers, value.unpacked_numbers);
        EXPECT_EQ(decoded.texts, value.texts);
        EXPECT_EQ(decoded.blobs[0].data, value.blobs[0].data);
        EXPECT_EQ(decoded.blobs[1].data, value.blobs[1].data);
        EXPECT_EQ(decoded.levels[0].value, 1u);
        EXPECT_EQ(decoded.levels[1].value, 2u);
        EXPECT_EQ(decoded.items[0].value, 31);
        EXPECT_EQ(decoded.items[1].value, -32);
    }

    TEST(Codegen, FixedSequenceCountsElementsAcrossOccurrences) {
        // Two separate packed occurrences form one fixed-size sequence.
        std::string bytes{
            static_cast<char>((1 << 3) | 2), 1, 7,
            static_cast<char>((1 << 3) | 2), 1, 8};
        msg::FixedNumbers decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));
        EXPECT_EQ(decoded.values[0], 7);
        EXPECT_EQ(decoded.values[1], 8);
    }

    TEST(Codegen, FixedSequenceDecodeOverwritesFromTheBeginning) {
        std::string first{
            static_cast<char>((1 << 3) | 2), 2, 7, 8};
        std::string second{
            static_cast<char>((1 << 3) | 2), 2, 9, 10};
        msg::FixedNumbers decoded;
        protozero::pbf_reader first_reader{first.data(), first.size()};
        ASSERT_TRUE(pbf::decode(first_reader, decoded));
        protozero::pbf_reader second_reader{second.data(), second.size()};
        ASSERT_TRUE(pbf::decode(second_reader, decoded));
        EXPECT_EQ(decoded.values[0], 9);
        EXPECT_EQ(decoded.values[1], 10);
    }

    TEST(Codegen, FixedSequenceTooFewElementsReportsSizeInsufficient) {
        std::string bytes{
            static_cast<char>((1 << 3) | 2), 1, 7};
        msg::FixedNumbers decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_insufficient));
        EXPECT_EQ(status.first().flag, rosidl_protozero::decode_status::size_insufficient);
        EXPECT_EQ(status.first().field, msg::FixedNumbers::VALUES_NUMBER);
        EXPECT_EQ(decoded.values[0], 7);
    }

    TEST(Codegen, FixedSequenceTooManyElementsReportsSizeExceeded) {
        std::string bytes{
            static_cast<char>((1 << 3) | 2), 3, 7, 8, 9};
        msg::FixedNumbers decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        auto const status = pbf::decode(reader, decoded);

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        EXPECT_FALSE(status.has(rosidl_protozero::decode_status::size_insufficient));
        EXPECT_EQ(decoded.values[0], 7);
        EXPECT_EQ(decoded.values[1], 8);
    }

    TEST(Codegen, FixedSequenceSizeLimitReportsBothFailures) {
        std::string bytes{
            static_cast<char>((1 << 3) | 2), 2, 7, 8};
        msg::FixedNumbers decoded;
        protozero::pbf_reader reader{bytes.data(), bytes.size()};
        rosidl_protozero::decode_options options;
        options.max_elements = 1;
        auto const status = pbf::decode(reader, decoded, options, std::allocator<void>{});

        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_exceeded));
        EXPECT_TRUE(status.has(rosidl_protozero::decode_status::size_insufficient));
        EXPECT_EQ(status.first().flag, rosidl_protozero::decode_status::size_exceeded);
        EXPECT_EQ(decoded.values[0], 7);
    }

    // A negative enum value costs ten bytes on the wire; it has to come back as the
    // declared value instead of being rejected by the closed-enum check.
    TEST(Codegen, SignedEnumNegativeValueRoundTrip) {
        msg::Options value;
        value.direction.value = cases::kDirectionDown;

        std::string const buffer = encode<msg::Options, pbf::Options>(value);

        msg::Options decoded;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        EXPECT_EQ(decoded.direction.value, cases::kDirectionDown);
    }

    // An enum wrapper has no tag, so its encode() takes the buffer: protozero only
    // writes a bare varint through the buffer, never through the builder.
    TEST(Codegen, EnumWrapperEncodesABareVarint) {
        msg::Direction value;
        value.value = cases::kDirectionDown;

        std::string buffer;
        ASSERT_TRUE(pbf::encode(value, buffer));

        // -1 sign-extends to a ten byte varint, and no tag precedes it.
        EXPECT_EQ(buffer.size(), 10u);

        msg::Direction decoded;
        auto const status =
            pbf::decode(protozero::data_view{buffer.data(), buffer.size()}, decoded);
        ASSERT_TRUE(status);
        EXPECT_EQ(decoded.value, cases::kDirectionDown);
    }

    // rosidl_field.optional adds the has_ flag a proto3 scalar does not have: a
    // cleared flag must keep the value off the wire.
    TEST(Codegen, OptionsPresenceFollowsTheFlag) {
        msg::Options value = cases::make_options();
        value.has_present_int = false;

        std::string const buffer = encode<msg::Options, pbf::Options>(value);

        msg::Options decoded;
        decoded.present_int = -1;
        decoded.has_present_int = true;
        protozero::pbf_reader reader{buffer.data(), buffer.size()};
        ASSERT_TRUE(pbf::decode(reader, decoded));

        // The payload omits the field, and decode() merges: the destination keeps
        // what it held. Call clear() first to drop it.
        EXPECT_TRUE(decoded.has_present_int);
        EXPECT_EQ(decoded.present_int, -1);
        EXPECT_EQ(decoded.narrow_int, cases::kNarrowInt);
    }

    TEST(Codegen, EmptyMapWritesNothing) {
        std::string const buffer = encode<msg::Maps, pbf::Maps>(msg::Maps{});
        EXPECT_TRUE(buffer.empty());
    }
} // namespace
