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

#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include <rosidl_protozero/encode_status.hpp>
#include <rosidl_protozero_runtime/pbf/any.hpp>

#include "cases.hpp"

namespace {
    namespace msg = rosidl_protozero_tests::msg;
    namespace pbf = rosidl_protozero_tests::pbf;

    std::string to_hex(std::string const &data) {
        static char const *const kDigits = "0123456789abcdef";

        std::string hex;
        hex.reserve(2 * data.size());
        for (unsigned char c: data) {
            hex.push_back(kDigits[c >> 4]);
            hex.push_back(kDigits[c & 0x0FU]);
        }
        return hex;
    }

    std::string from_hex(std::string const &hex) {
        auto nibble = [](char c) -> int {
            if (c >= '0' && c <= '9') {
                return c - '0';
            }
            if (c >= 'a' && c <= 'f') {
                return c - 'a' + 10;
            }
            if (c >= 'A' && c <= 'F') {
                return c - 'A' + 10;
            }
            std::fprintf(stderr, "invalid hex digit '%c'\n", c);
            std::exit(2);
        };

        if (hex.size() % 2 != 0) {
            std::fprintf(stderr, "hex string has an odd number of digits\n");
            std::exit(2);
        }

        std::string data;
        data.reserve(hex.size() / 2);
        for (std::size_t i = 0; i < hex.size(); i += 2) {
            data.push_back(static_cast<char>((nibble(hex[i]) << 4) | nibble(hex[i + 1])));
        }
        return data;
    }

    template<typename MessageT, typename TagsT>
    std::string encode_message(MessageT const &value) {
        std::string buffer;
        protozero::basic_pbf_builder<std::string, TagsT> builder{buffer};
        auto const status = pbf::encode(value, builder);
        if (!status) {
            std::fprintf(stderr, "encode failed: %.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            std::exit(3);
        }
        return buffer;
    }

    void print_scalars(msg::Scalars const &value) {
        std::printf("double_value=%.17g\n", value.double_value);
        std::printf("float_value=%.17g\n", static_cast<double>(value.float_value));
        std::printf("int_value=%d\n", static_cast<int>(value.int_value));
        std::printf("long_value=%lld\n", static_cast<long long>(value.long_value));
        std::printf("uint_value=%u\n", value.uint_value);
        std::printf("ulong_value=%llu\n", static_cast<unsigned long long>(value.ulong_value));
        std::printf("zigzag_value=%d\n", static_cast<int>(value.zigzag_value));
        std::printf("zigzag_long_value=%lld\n", static_cast<long long>(value.zigzag_long_value));
        std::printf("fixed_value=%u\n", value.fixed_value);
        std::printf(
            "fixed_long_value=%llu\n", static_cast<unsigned long long>(value.fixed_long_value));
        std::printf("signed_fixed_value=%d\n", static_cast<int>(value.signed_fixed_value));
        std::printf(
            "signed_fixed_long_value=%lld\n",
            static_cast<long long>(value.signed_fixed_long_value));
        std::printf("boolean_value=%d\n", value.boolean_value ? 1 : 0);
        std::printf("sample_value=%u\n", value.sample_value.value);
        std::printf("nested_value.value=%d\n", static_cast<int>(value.nested_value.value));
    }

    void print_nested(msg::Nested const &value) {
        std::printf("value=%d\n", static_cast<int>(value.value));
    }

    std::string join_strings(std::vector<std::string> const &values) {
        std::string joined;
        for (std::size_t i = 0; i < values.size(); ++i) {
            if (i) {
                joined += ',';
            }
            joined += values[i];
        }
        return joined;
    }

    void print_presence(msg::Presence const &value) {
        std::printf("has_count=%d\n", value.has_count ? 1 : 0);
        std::printf("count=%d\n", static_cast<int>(value.count));
        std::printf("has_label=%d\n", value.has_label ? 1 : 0);
        std::printf("label=%s\n", value.label.c_str());
        std::printf("stamp.sec=%d\n", static_cast<int>(value.stamp.sec));
        std::printf("stamp.nanosec=%u\n", static_cast<unsigned int>(value.stamp.nanosec));
        std::printf("timeout.sec=%d\n", static_cast<int>(value.timeout.sec));
        std::printf("timeout.nanosec=%u\n", static_cast<unsigned int>(value.timeout.nanosec));
    }

    void print_maps(msg::Maps const &value) {
        std::printf("by_name=");
        for (std::size_t i = 0; i < value.by_name.size(); ++i) {
            std::printf(
                "%s%s:%d",
                i ? "," : "",
                value.by_name[i].key.c_str(),
                static_cast<int>(value.by_name[i].value));
        }
        std::printf("\n");

        std::printf("by_id=");
        for (std::size_t i = 0; i < value.by_id.size(); ++i) {
            std::printf(
                "%s%d:%s",
                i ? "," : "",
                static_cast<int>(value.by_id[i].key),
                value.by_id[i].value.c_str());
        }
        std::printf("\n");
    }

    template<typename ContainerT>
    void print_int_list(char const *label, ContainerT const &values) {
        std::printf("%s=", label);
        for (std::size_t i = 0; i < values.size(); ++i) {
            std::printf("%s%d", i ? "," : "", static_cast<int>(values[i]));
        }
        std::printf("\n");
    }

    void print_legacy(msg::Legacy const &value) {
        std::printf("required_value=%d\n", static_cast<int>(value.required_value));
        std::printf("optional_value=%d\n", static_cast<int>(value.optional_value));
        std::printf("has_required_value=%d\n", value.has_required_value ? 1 : 0);
        print_int_list("unpacked_numbers", value.unpacked_numbers);
        print_int_list("packed_numbers", value.packed_numbers);
    }

    void print_options(msg::Options const &value) {
        std::printf("narrow_int=%d\n", static_cast<int>(value.narrow_int));
        std::printf("has_present_int=%d\n", value.has_present_int ? 1 : 0);
        std::printf("present_int=%d\n", static_cast<int>(value.present_int));
        print_int_list("bounded_ints", value.bounded_ints);
        std::printf("level=%u\n", static_cast<unsigned int>(value.level.value));
        std::printf("direction=%d\n", static_cast<int>(value.direction.value));
        std::printf("pick=%u\n", static_cast<unsigned int>(value.pick));
        std::printf("number=%d\n", static_cast<int>(value.number));
        std::printf("name=%s\n", value.name.c_str());
    }

    void print_collections(msg::Collections const &value) {
        std::printf("text=%s\n", value.text.c_str());
        std::printf("blob=%s\n", to_hex(std::string(value.blob.data.begin(), value.blob.data.end())).c_str());

        print_int_list("packed_numbers", value.packed_numbers);
        print_int_list("unpacked_numbers", value.unpacked_numbers);

        std::printf("texts=");
        for (std::size_t i = 0; i < value.texts.size(); ++i) {
            std::printf("%s%s", i ? "," : "", value.texts[i].c_str());
        }
        std::printf("\n");

        std::printf("blobs=");
        for (std::size_t i = 0; i < value.blobs.size(); ++i) {
            std::printf(
                "%s%s",
                i ? "," : "",
                to_hex(std::string(value.blobs[i].data.begin(), value.blobs[i].data.end()))
                    .c_str());
        }
        std::printf("\n");

        std::printf("items=");
        for (std::size_t i = 0; i < value.items.size(); ++i) {
            std::printf("%s%d", i ? "," : "", static_cast<int>(value.items[i].value));
        }
        std::printf("\n");

        std::printf("colors=");
        for (std::size_t i = 0; i < value.colors.size(); ++i) {
            std::printf("%s%u", i ? "," : "", value.colors[i].value);
        }
        std::printf("\n");

        std::printf("unpacked_colors=");
        for (std::size_t i = 0; i < value.unpacked_colors.size(); ++i) {
            std::printf("%s%u", i ? "," : "", value.unpacked_colors[i].value);
        }
        std::printf("\n");

        std::printf("choice=%u\n", value.choice);
        std::printf("color=%u\n", value.color.value);
        std::printf("number=%d\n", static_cast<int>(value.number));
        std::printf("name=%s\n", value.name.c_str());
        std::printf("item.value=%d\n", static_cast<int>(value.item.value));
    }

    std::string encode_case(std::string const &name) {
        if (name == "any") {
            rosidl_protozero_runtime::msg::Any value;
            value.type_url = "type.example/custom.Payload";
            value.value.data = {0x00, 0x01, 'p', 'a', 'y', 'l', 'o', 'a', 'd', 0xff};
            std::string buffer;
            protozero::basic_pbf_builder<
                std::string, rosidl_protozero_runtime::pbf::Any> builder{buffer};
            auto const status = rosidl_protozero_runtime::pbf::encode(value, builder);
            if (!status) {
                std::fprintf(stderr, "encode failed\n");
                std::exit(3);
            }
            return buffer;
        }
        if (name == "scalars") {
            return encode_message<msg::Scalars, pbf::Scalars>(cases::make_scalars());
        }
        if (name == "nested") {
            return encode_message<msg::Nested, pbf::Nested>(cases::make_nested());
        }
        if (name == "legacy") {
            return encode_message<msg::Legacy, pbf::Legacy>(cases::make_legacy());
        }
        if (name == "collections") {
            return encode_message<msg::Collections, pbf::Collections>(cases::make_collections());
        }
        if (name == "collections_enum_oneof") {
            return encode_message<msg::Collections, pbf::Collections>(
                cases::make_collections_enum_oneof());
        }
        if (name == "maps") {
            return encode_message<msg::Maps, pbf::Maps>(cases::make_maps());
        }
        if (name == "presence") {
            return encode_message<msg::Presence, pbf::Presence>(cases::make_presence());
        }
        if (name == "presence_sparse") {
            return encode_message<msg::Presence, pbf::Presence>(msg::Presence{});
        }
        if (name == "options") {
            return encode_message<msg::Options, pbf::Options>(cases::make_options());
        }

        std::fprintf(stderr, "unknown case '%s'\n", name.c_str());
        std::exit(2);
    }

    // Exit code is 0 when the decode status is ok, 1 when it carries an error. The
    // status is printed as a 'status=' line so tests can tell the cases apart.
    int decode_case(std::string const &name, std::string const &bytes) {
        protozero::pbf_reader reader{bytes.data(), bytes.size()};

        if (name == "any") {
            rosidl_protozero_runtime::msg::Any value;
            auto const status = rosidl_protozero_runtime::pbf::decode(reader, value);
            std::printf(
                "status=%.*s\n",
                static_cast<int>(status.to_string().size()),
                status.to_string().data());
            std::printf("type_url=%s\n", value.type_url.c_str());
            std::printf(
                "value=%s\n",
                to_hex(std::string(value.value.data.begin(), value.value.data.end())).c_str());
            return status ? 0 : 1;
        }
        if (name == "scalars") {
            msg::Scalars value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_scalars(value);
            return status ? 0 : 1;
        }
        if (name == "nested") {
            msg::Nested value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_nested(value);
            return status ? 0 : 1;
        }
        if (name == "legacy") {
            msg::Legacy value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_legacy(value);
            return status ? 0 : 1;
        }
        if (name == "collections") {
            msg::Collections value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_collections(value);
            return status ? 0 : 1;
        }
        if (name == "maps") {
            msg::Maps value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_maps(value);
            return status ? 0 : 1;
        }
        if (name == "presence") {
            msg::Presence value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_presence(value);
            return status ? 0 : 1;
        }
        if (name == "options") {
            msg::Options value;
            auto const status = pbf::decode(reader, value);
            std::printf("status=%.*s\n", static_cast<int>(status.to_string().size()), status.to_string().data());
            print_options(value);
            return status ? 0 : 1;
        }

        std::fprintf(stderr, "unknown case '%s'\n", name.c_str());
        return 2;
    }
} // namespace

int main(int argc, char **argv) {
    if (argc < 3) {
        std::fprintf(
            stderr,
            "usage:\n"
            "  %s encode <case>\n"
            "  %s decode <case> <hex>\n",
            argv[0],
            argv[0]);
        return 2;
    }

    std::string const command = argv[1];
    std::string const name = argv[2];

    if (command == "encode") {
        std::printf("%s\n", to_hex(encode_case(name)).c_str());
        return 0;
    }

    if (command == "decode") {
        if (argc < 4) {
            std::fprintf(stderr, "decode requires a hex payload\n");
            return 2;
        }
        return decode_case(name, from_hex(argv[3]));
    }

    std::fprintf(stderr, "unknown command '%s'\n", command.c_str());
    return 2;
}
