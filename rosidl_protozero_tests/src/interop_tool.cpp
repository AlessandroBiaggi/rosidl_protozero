#include <cstdio>
#include <cstdlib>
#include <string>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include "cases.hpp"

namespace
{

namespace msg = rosidl_protozero_tests::msg;
namespace pbf = rosidl_protozero_tests::pbf;

std::string to_hex(std::string const & data)
{
  static char const * const kDigits = "0123456789abcdef";

  std::string hex;
  hex.reserve(2 * data.size());
  for (unsigned char c : data) {
    hex.push_back(kDigits[c >> 4]);
    hex.push_back(kDigits[c & 0x0FU]);
  }
  return hex;
}

std::string from_hex(std::string const & hex)
{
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
std::string encode_message(MessageT const & value)
{
  std::string buffer;
  // encode() takes the builder by value and basic_pbf_builder is not copyable,
  // so it has to be passed as a temporary until phase 2 changes the signature.
  if (!pbf::encode(value, protozero::basic_pbf_builder<std::string, TagsT>{buffer})) {
    std::fprintf(stderr, "encode failed\n");
    std::exit(3);
  }
  return buffer;
}

void print_scalars(msg::Scalars const & value)
{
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

void print_nested(msg::Nested const & value)
{
  std::printf("value=%d\n", static_cast<int>(value.value));
}

void print_legacy(msg::Legacy const & value)
{
  std::printf("required_value=%d\n", static_cast<int>(value.required_value));
  std::printf("optional_value=%d\n", static_cast<int>(value.optional_value));
  std::printf("has_required_value=%d\n", value.has_required_value ? 1 : 0);
}

std::string encode_case(std::string const & name)
{
  if (name == "scalars") {
    return encode_message<msg::Scalars, pbf::Scalars>(cases::make_scalars());
  }
  if (name == "nested") {
    return encode_message<msg::Nested, pbf::Nested>(cases::make_nested());
  }
  if (name == "legacy") {
    return encode_message<msg::Legacy, pbf::Legacy>(cases::make_legacy());
  }

  std::fprintf(stderr, "unknown case '%s'\n", name.c_str());
  std::exit(2);
}

// Exit code is the decode status: 0 on success, non-zero otherwise. Phase 3
// replaces the boolean with the typed status without changing this contract.
int decode_case(std::string const & name, std::string const & bytes)
{
  protozero::pbf_reader reader{bytes.data(), bytes.size()};

  if (name == "scalars") {
    msg::Scalars value;
    bool const ok = pbf::decode(reader, value);
    print_scalars(value);
    return ok ? 0 : 1;
  }
  if (name == "nested") {
    msg::Nested value;
    bool const ok = pbf::decode(reader, value);
    print_nested(value);
    return ok ? 0 : 1;
  }
  if (name == "legacy") {
    msg::Legacy value;
    bool const ok = pbf::decode(reader, value);
    print_legacy(value);
    return ok ? 0 : 1;
  }

  std::fprintf(stderr, "unknown case '%s'\n", name.c_str());
  return 2;
}

}  // namespace

int main(int argc, char ** argv)
{
  if (argc < 3) {
    std::fprintf(
      stderr,
      "usage:\n"
      "  %s encode <case>\n"
      "  %s decode <case> <hex>\n",
      argv[0], argv[0]);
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
