#ifndef ROSIDL_PROTOZERO_TESTS__SRC__CASES_HPP_
#define ROSIDL_PROTOZERO_TESTS__SRC__CASES_HPP_

#include <cstdint>
#include <string>

#include <rosidl_protozero_tests/pbf/legacy.hpp>
#include <rosidl_protozero_tests/pbf/nested.hpp>
#include <rosidl_protozero_tests/pbf/scalars.hpp>

// Values shared by the gtest executable and the interop tool. They are
// deliberately non-default and exactly representable so that comparing them
// with google.protobuf is bit-for-bit.
namespace cases
{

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

inline msg::Nested make_nested()
{
  msg::Nested value;
  value.value = kNestedValue;
  return value;
}

inline msg::Scalars make_scalars()
{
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

inline msg::Legacy make_legacy()
{
  msg::Legacy value;
  value.has_required_value = true;
  value.required_value = kRequiredValue;
  value.optional_value = kOptionalValue;
  return value;
}

}  // namespace cases

#endif  // ROSIDL_PROTOZERO_TESTS__SRC__CASES_HPP_
