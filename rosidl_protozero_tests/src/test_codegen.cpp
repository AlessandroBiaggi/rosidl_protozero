#include <string>

#include <gtest/gtest.h>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/buffer_string.hpp>
#include <protozero/pbf_reader.hpp>

#include "cases.hpp"

namespace
{

namespace msg = rosidl_protozero_tests::msg;
namespace pbf = rosidl_protozero_tests::pbf;

template<typename MessageT, typename TagsT>
std::string encode(MessageT const & value)
{
  std::string buffer;
  // encode() takes the builder by value and basic_pbf_builder is not copyable,
  // so it has to be passed as a temporary until phase 2 changes the signature.
  EXPECT_TRUE(pbf::encode(value, protozero::basic_pbf_builder<std::string, TagsT>{buffer}));
  return buffer;
}

TEST(Codegen, ScalarsRoundTrip)
{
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

TEST(Codegen, NestedRoundTrip)
{
  std::string const buffer = encode<msg::Nested, pbf::Nested>(cases::make_nested());

  msg::Nested decoded;
  protozero::pbf_reader reader{buffer.data(), buffer.size()};
  ASSERT_TRUE(pbf::decode(reader, decoded));

  EXPECT_EQ(decoded.value, cases::kNestedValue);
}

TEST(Codegen, LegacyRoundTrip)
{
  std::string const buffer = encode<msg::Legacy, pbf::Legacy>(cases::make_legacy());

  msg::Legacy decoded;
  protozero::pbf_reader reader{buffer.data(), buffer.size()};
  ASSERT_TRUE(pbf::decode(reader, decoded));

  EXPECT_TRUE(decoded.has_required_value);
  EXPECT_EQ(decoded.required_value, cases::kRequiredValue);
  EXPECT_EQ(decoded.optional_value, cases::kOptionalValue);
}

// decode() merges into the destination: it resets presence flags and repeated
// fields, but leaves scalar values the payload does not mention untouched.
TEST(Codegen, EmptyInputDecodesSuccessfully)
{
  std::string empty;
  protozero::pbf_reader reader{empty.data(), empty.size()};

  msg::Legacy decoded;
  ASSERT_TRUE(pbf::decode(reader, decoded));

  EXPECT_FALSE(decoded.has_required_value);
  EXPECT_EQ(decoded.required_value, 0);
}

TEST(Codegen, ScalarFieldIsNotWrittenWhenFlagIsClear)
{
  msg::Legacy value;
  value.optional_value = cases::kOptionalValue;
  // has_required_value stays false, so the encoder must skip the field.

  std::string const buffer = encode<msg::Legacy, pbf::Legacy>(value);

  msg::Legacy decoded;
  protozero::pbf_reader reader{buffer.data(), buffer.size()};
  ASSERT_TRUE(pbf::decode(reader, decoded));
  EXPECT_FALSE(decoded.has_required_value);
  EXPECT_EQ(decoded.optional_value, cases::kOptionalValue);
}

}  // namespace
