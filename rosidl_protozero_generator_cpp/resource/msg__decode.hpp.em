@# Copyright 2026 Alessandro Biaggi
@#
@# Licensed under the Apache License, Version 2.0 (the "License");
@# you may not use this file except in compliance with the License.
@# You may obtain a copy of the License at
@#
@#     http://www.apache.org/licenses/LICENSE-2.0
@#
@# Unless required by applicable law or agreed to in writing, software
@# distributed under the License is distributed on an "AS IS" BASIS,
@# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
@# See the License for the specific language governing permissions and
@# limitations under the License.
@
// generated from rosidl_protozero_generator_cpp/resource/msg__decode.hpp.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/pbf/detail/<name>__decode.hpp files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate decode() for
@#  - naming_convention (CppNamingConvention): file and identifier names
@#  - proto_types (dict): generated C++ package, namespace and struct for
@#    each protobuf type name
@#  - all_messages (dict): every message in the generation closure
@#######################################################################
@
@{
import itertools

from google.protobuf.descriptor_pb2 import DescriptorProto, EnumDescriptorProto, FieldDescriptorProto

from rosidl_protozero_adapter.utils import \
    is_oneof_member, \
    is_synthetic_oneof

from rosidl_protozero_generator_cpp import deduce_cpp_type, deduce_cpp_type_name
from rosidl_protozero_generator_cpp.utils import \
    is_fixed_sequence, \
    is_packable, \
    is_repeated, \
    is_required

header_guard = naming_convention.header_guard(package_name, 'protozero', 'detail', *pkg_and_msg_name, 'decode')

namespace = naming_convention.namespace()
struct_name = naming_convention.struct(pkg_and_msg_name)
decode_decl_name = naming_convention.decode_decl()
validate_decl_name = naming_convention.validate_decl()

includes = set()
if isinstance(message, DescriptorProto):
    for field in filter(lambda f, T=FieldDescriptorProto.Type: f.type in (T.TYPE_MESSAGE, T.TYPE_ENUM), message.field):
        field_cpp_package, field_type_name = deduce_cpp_type_name(field, proto_types)
        includes.add((field_cpp_package, field_type_name))
}@
#ifndef @(header_guard)
#define @(header_guard)

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <type_traits>

#include <protozero/pbf_reader.hpp>
#include <protozero/types.hpp>
#include <protozero/varint.hpp>

#include <rosidl_protozero/decode_options.hpp>
#include <rosidl_protozero/decode_status.hpp>

#include <@(package_name)/@(naming_convention.struct_header_path(pkg_and_msg_name))>
@[if isinstance(message, EnumDescriptorProto)]@
#include <@(package_name)/@(naming_convention.struct_values_header_path(pkg_and_msg_name))>
@[else]@
#include <@(package_name)/@(naming_convention.struct_tags_header_path(pkg_and_msg_name))>
@[end if]@
#include <@(package_name)/@(naming_convention.visibility_control_header_path())>

@[for field_cpp_package, field_type_name in sorted(includes)]@
#include <@(field_cpp_package)/@(naming_convention.struct_decode_header_path(field_type_name))>
@[end for]@

namespace @(package_name)::@(namespace) {

@[if isinstance(message, EnumDescriptorProto)]@
@{  _, field_cpp_type, _, field_pbf_type, _, _, _, _ = deduce_cpp_type(message, proto_types) }@
    // Declared before decode(), which reads the value through it. The optional
    // arguments only feed the failure record; a caller that knows them passes the
    // field number, the nesting level and the byte offset.
    template<typename AllocatorT, typename FieldT = std::uint32_t>
    @(naming_convention.visibility_control_public())
    rosidl_protozero::decode_status @(validate_decl_name)(
        const @(field_pbf_type) raw_value,
        @(package_name)::msg::@(struct_name)_<AllocatorT> &dst,
        const FieldT field = static_cast<FieldT>(0),
        const std::uint32_t depth = 0,
        const std::uint32_t offset = 0
    ) noexcept {
        rosidl_protozero::decode_status status{};
@[  if field_cpp_type != field_pbf_type]@
        using value_type = std::common_type_t<@(field_pbf_type), @(field_cpp_type)>;
        constexpr auto min = static_cast<value_type>(std::numeric_limits<@(field_cpp_type)>::lowest());
        constexpr auto max = static_cast<value_type>(std::numeric_limits<@(field_cpp_type)>::max());
        const auto value = static_cast<value_type>(raw_value);
        if (!(min <= value && value <= max)) {
            status.record(
                rosidl_protozero::decode_status::invalid_scalar_value, field, depth, offset);
            return status;
        }
@[  end if]@
        switch (static_cast<@(struct_name)>(raw_value)) {
@{  values = list({v.number: v for v in message.value}.values()) }@
@[  for value in values[:-1]]@
            case @(struct_name)::@(naming_convention.enum_value(message.name, value.name)):
@[  end for]@
            case @(struct_name)::@(naming_convention.enum_value(message.name, values[-1].name)): {
@[  if field_cpp_type != field_pbf_type]@
                dst.@(naming_convention.enum_field(pkg_and_msg_name)) = static_cast<@(field_cpp_type)>(raw_value);
@[  else]@
                dst.@(naming_convention.enum_field(pkg_and_msg_name)) = raw_value;
@[  end if]@
                return rosidl_protozero::decode_status::ok;
            }
            default: {
                status.record(
                    rosidl_protozero::decode_status::invalid_enum_value, field, depth, offset);
                return status;
            }
        }
    }
@[end if]@

@[if isinstance(message, EnumDescriptorProto)]@
    // The wire form is a bare varint, so decode() reads the bytes directly:
    // pbf_reader expects a tag first, and an enum wrapper has none.
    template<typename AllocatorT>
    @(naming_convention.visibility_control_public())
    rosidl_protozero::decode_status @(decode_decl_name)(
             protozero::data_view src,
             @(package_name)::msg::@(struct_name)_<AllocatorT> &dst
    ) noexcept {
        rosidl_protozero::decode_status status{};
        try {
            const char * position = src.data();
            status |= @(validate_decl_name)(
                static_cast<std::int32_t>(
                    protozero::decode_varint(&position, src.data() + src.size())),
                dst);
        } catch (...) {
            // Truncated payloads are reported, not thrown.
            status |= rosidl_protozero::decode_status::malformed_input;
        }
        return status;
    }
@[else]@
    template<typename AllocatorT>
    @(naming_convention.visibility_control_public())
    rosidl_protozero::decode_status @(decode_decl_name)(
             protozero::pbf_reader src,
             @(package_name)::msg::@(struct_name)_<AllocatorT> &dst,
             const rosidl_protozero::decode_options options,
             const AllocatorT &alloc = AllocatorT()
    ) noexcept {
        rosidl_protozero::decode_status status{};
        if (options.depth > options.max_depth) {
            status.record(rosidl_protozero::decode_status::limit_exceeded, 0U, options.depth);
            return status;
        }
        if (options.depth == 0U && src.data().size() > options.max_bytes) {
            status.record(rosidl_protozero::decode_status::limit_exceeded);
            return status;
        }
        const auto start = src.data().size();
@[  for field in filter(is_repeated, message.field)]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
        const auto capacity_@(field_name) = std::min<std::size_t>(
            options.max_elements, dst.@(field_name).max_size());
@[      if is_fixed_sequence(field)]@
        std::size_t index_@(field_name) = 0;
@[      end if]@
@[  end for]@
@[  for field in filter(is_packable, message.field)]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
@{      field_cpp_package, field_cpp_type, field_pbf_wire_type, field_pbf_type, field_pbf_getter, _, packed_pbf_getter, _ = deduce_cpp_type(field, proto_types) }@
@{      field_is_fixed_sequence = is_fixed_sequence(field) }@
        @# Both wire encodings of @(field_name) place the elements in order; only
        @# the source differs. The field stops at whichever bound
        @# is lower, the decode option or the IDL capacity.
        [[maybe_unused]] const auto append_@(field_name) = [&](@(field_pbf_type) raw_value) -> bool {
            if (@(field_is_fixed_sequence ? f"index_{field_name}" ! f"dst.{field_name}.size()") >= capacity_@(field_name)) {
                status.record(
                    rosidl_protozero::decode_status::limit_exceeded,
                    @(struct_name)::@(field_name),
                    options.depth);
                return false;
            }
@[      if field_is_fixed_sequence]@
            const auto index = index_@(field_name)++;
@[      end if]@
@[      if field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
@[          if field_is_fixed_sequence]@
            dst.@(field_name)[index] = @(naming_convention.struct_type(*deduce_cpp_type_name(field, proto_types)))(alloc);
            status |= @(field_cpp_package)::@(namespace)::@(validate_decl_name)(
                raw_value,
                dst.@(field_name)[index],
                @(struct_name)::@(field_name),
                options.depth,
                static_cast<std::uint32_t>(start - src.data().size()));
@[          else]@
            (void) dst.@(field_name).emplace_back(alloc);
            status |= @(field_cpp_package)::@(namespace)::@(validate_decl_name)(
                raw_value,
                dst.@(field_name).back(),
                @(struct_name)::@(field_name),
                options.depth,
                static_cast<std::uint32_t>(start - src.data().size()));
@[          end if]@
@[      elif field_pbf_type != field_cpp_type]@
@[          if field_is_fixed_sequence]@
            dst.@(field_name)[index] = {};
@[          end if]@
            using value_type = std::common_type_t<@(field_pbf_type), @(field_cpp_type)>;
            constexpr auto min = static_cast<value_type>(std::numeric_limits<@(field_cpp_type)>::lowest());
            constexpr auto max = static_cast<value_type>(std::numeric_limits<@(field_cpp_type)>::max());
            const auto value = static_cast<value_type>(raw_value);
            if (min <= value && value <= max) {
@[          if field_is_fixed_sequence]@
                dst.@(field_name)[index] = static_cast<@(field_cpp_type)>(raw_value);
@[          else]@
                (void) dst.@(field_name).emplace_back(static_cast<@(field_cpp_type)>(raw_value));
@[          end if]@
            } else {
                status.record(
                    rosidl_protozero::decode_status::invalid_scalar_value,
                    @(struct_name)::@(field_name),
                    options.depth,
                    static_cast<std::uint32_t>(start - src.data().size()));
            }
@[      else]@
@[          if field_is_fixed_sequence]@
            dst.@(field_name)[index] = raw_value;
@[          else]@
            (void) dst.@(field_name).emplace_back(raw_value);
@[          end if]@
@[      end if]@
            return true;
        };
@[  end for]@
        try {
            while (src.next()) {
                switch (src.tag_and_type()) {
@[  for field in message.field]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
@{      field_cpp_package, field_cpp_type, field_pbf_wire_type, field_pbf_type, field_pbf_getter, _, packed_pbf_getter, _ = deduce_cpp_type(field, proto_types) }@
@{      field_is_fixed_sequence = is_fixed_sequence(field) }@
@{      is_oneof = is_oneof_member(field, message) }@
@{      flag_field = message.oneof_decl[field.oneof_index] if is_oneof else field }@
@[      if is_packable(field)]@
                    // protobuf parsers accept both encodings of a packable
                    // repeated field, whatever the declaration says.
                    case protozero::tag_and_type(@(struct_name)::@(field_name), protozero::pbf_wire_type::@(field_pbf_wire_type)): {
@[          if flag_field.name in field_flag_by_name[pkg_and_msg_name]]@
                        dst.@(naming_convention.field_flag(pkg_and_msg_name, flag_field.name)) = true;
@[          end if]@
                        (void) append_@(field_name)(src.@(field_pbf_getter)());
                        break;
                    }
                    case protozero::tag_and_type(@(struct_name)::@(field_name), protozero::pbf_wire_type::length_delimited): {
@[          if flag_field.name in field_flag_by_name[pkg_and_msg_name]]@
                        dst.@(naming_convention.field_flag(pkg_and_msg_name, flag_field.name)) = true;
@[          end if]@
                        const auto pi = src.@(packed_pbf_getter)();
@[          if not field_is_fixed_sequence]@
                        const auto room = dst.@(field_name).size() < capacity_@(field_name)
                            ? capacity_@(field_name) - dst.@(field_name).size() : 0;
                        dst.@(field_name).reserve(
                            dst.@(field_name).size() + std::min<std::size_t>(pi.size(), room));
@[          end if]@
                        for (auto it = pi.cbegin(); it != pi.cend(); ++it) {
                            if (!append_@(field_name)(*it)) {
                                break;
                            }
                        }
                        break;
                    }
@[      elif field.label == FieldDescriptorProto.Label.LABEL_REPEATED]@
                    case protozero::tag_and_type(@(struct_name)::@(field_name), protozero::pbf_wire_type::@(field_pbf_wire_type)): {
@[          if flag_field.name in field_flag_by_name[pkg_and_msg_name]]@
                        dst.@(naming_convention.field_flag(pkg_and_msg_name, flag_field.name)) = true;
@[          end if]@
@[          if field_is_fixed_sequence]@
                        if (index_@(field_name) >= capacity_@(field_name)) {
                            status.record(
                                rosidl_protozero::decode_status::limit_exceeded,
                                @(struct_name)::@(field_name),
                                options.depth);
                            src.skip();
                            break;
                        }
                        const auto index = index_@(field_name)++;
@[              if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{                  pbf_package = deduce_cpp_type_name(field, proto_types)[0] }@
                        dst.@(field_name)[index] = @(naming_convention.struct_type(*deduce_cpp_type_name(field, proto_types)))(alloc);
                        const auto sub = src.@(field_pbf_getter)();
                        status |= @(pbf_package)::@(namespace)::@(decode_decl_name)(
                            sub, dst.@(field_name)[index], options.descend(), alloc);
@[              elif field.type == FieldDescriptorProto.Type.TYPE_BYTES]@
                        const auto data = src.@(field_pbf_getter)();
                        dst.@(field_name)[index].data.assign(
                            reinterpret_cast<std::uint8_t const *>(data.data()),
                            reinterpret_cast<std::uint8_t const *>(data.data()) + data.size());
@[              else]@
@{                  assert field.type == FieldDescriptorProto.Type.TYPE_STRING }@
                        const auto data = src.@(field_pbf_getter)();
                        dst.@(field_name)[index].assign(data.data(), data.size());
@[              end if]@
@[          else]@
                        if (dst.@(field_name).size() >= capacity_@(field_name)) {
                            status.record(
                                rosidl_protozero::decode_status::limit_exceeded,
                                @(struct_name)::@(field_name),
                                options.depth);
                            src.skip();
                            break;
                        }
@[          if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{              pbf_package = deduce_cpp_type_name(field, proto_types)[0] }@
                        (void) dst.@(field_name).emplace_back(alloc);
                        const auto sub = src.@(field_pbf_getter)();
                        status |= @(pbf_package)::@(namespace)::@(decode_decl_name)(
                            sub, dst.@(field_name).back(), options.descend(), alloc);
@[          elif field.type == FieldDescriptorProto.Type.TYPE_BYTES]@
                        const auto data = src.@(field_pbf_getter)();
                        (void) dst.@(field_name).emplace_back();
                        dst.@(field_name).back().data.assign(
                            reinterpret_cast<std::uint8_t const *>(data.data()),
                            reinterpret_cast<std::uint8_t const *>(data.data()) + data.size());
@[          else]@
@{              assert field.type == FieldDescriptorProto.Type.TYPE_STRING }@
                        const auto data = src.@(field_pbf_getter)();
                        (void) dst.@(field_name).emplace_back();
                        dst.@(field_name).back().assign(data.data(), data.size());
@[          end if]@
@[          end if]@
                        break;
                    }
@[      else]@
                    case protozero::tag_and_type(@(struct_name)::@(field_name), protozero::pbf_wire_type::@(field_pbf_wire_type)): {
@[          if flag_field.name in field_flag_by_name[pkg_and_msg_name]]@
                        dst.@(naming_convention.field_flag(pkg_and_msg_name, flag_field.name)) = true;
@[          end if]@
@[          if is_oneof]@
@{              oneof_member = naming_convention.field(pkg_and_msg_name, flag_field.name) }@
                        dst.@(oneof_member) = static_cast<std::uint32_t>(@(package_name)::msg::@(struct_name)::@(naming_convention.field_number(pkg_and_msg_name, field.name)));
@[              for other in filter(lambda f, idx=field.oneof_index, name=field.name: f.HasField('oneof_index') and f.oneof_index == idx and f.name != name, message.field)]@
                        dst.@(naming_convention.field(pkg_and_msg_name, other.name)) =
                            decltype(dst.@(naming_convention.field(pkg_and_msg_name, other.name))){};
@[              end for]@
@[          end if]@
@[          if field.type not in (FieldDescriptorProto.Type.TYPE_MESSAGE, FieldDescriptorProto.Type.TYPE_ENUM, FieldDescriptorProto.Type.TYPE_BYTES, FieldDescriptorProto.Type.TYPE_STRING) and field_pbf_type != field_cpp_type]@
                        using value_type = std::common_type_t<@(field_pbf_type), @(field_cpp_type)>;
                        constexpr auto min = static_cast<value_type>(std::numeric_limits<@(field_cpp_type)>::lowest());
                        constexpr auto max = static_cast<value_type>(std::numeric_limits<@(field_cpp_type)>::max());
@[          end if]@
@[          if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{              pbf_package = deduce_cpp_type_name(field, proto_types)[0] }@
                        const auto sub = src.@(field_pbf_getter)();
                        status |= @(pbf_package)::@(namespace)::@(decode_decl_name)(
                            sub, dst.@(field_name), options.descend(), alloc);
@[          elif field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
                        const auto raw_value = src.@(field_pbf_getter)();
                        status |= @(field_cpp_package)::@(namespace)::@(validate_decl_name)(
                            raw_value,
                            dst.@(field_name),
                            @(struct_name)::@(field_name),
                            options.depth,
                            static_cast<std::uint32_t>(start - src.data().size()));
@[          elif field.type in (FieldDescriptorProto.Type.TYPE_BYTES, FieldDescriptorProto.Type.TYPE_STRING)]@
                        const auto data = src.@(field_pbf_getter)();
@[              if field.type == FieldDescriptorProto.Type.TYPE_BYTES]@
                        if (data.empty()) {
                            dst.@(field_name).data.clear();
                        } else {
                            dst.@(field_name).data.assign(
                                reinterpret_cast<std::uint8_t const *>(data.data()),
                                reinterpret_cast<std::uint8_t const *>(data.data()) + data.size());
                        }
@[              else]@
                        if (data.empty()) {
                            dst.@(field_name).clear();
                        } else {
                            dst.@(field_name).assign(data.data(), data.size());
                        }
@[              end if]@
@[          else]@
@[              if field_pbf_type != field_cpp_type]@
                        const auto raw_value = src.@(field_pbf_getter)();
                        const auto value = static_cast<value_type>(raw_value);
                        if (min <= value && value <= max) {
                            dst.@(field_name) = static_cast<@(field_cpp_type)>(raw_value);
                        } else {
                            status.record(
                                rosidl_protozero::decode_status::invalid_scalar_value,
                                @(struct_name)::@(field_name),
                                options.depth,
                                static_cast<std::uint32_t>(start - src.data().size()));
                        }
@[              else]@
                        dst.@(field_name) = src.@(field_pbf_getter)();
@[              end if]@
@[          end if]@
                        break;
                    }
@[      end if]@
@[  end for]@
                    default: {
                        // A known tag with the wire type its declaration does
                        // not use is an error; a tag this interface does not
                        // declare is a newer writer and stays non-fatal.
                        switch (static_cast<@(struct_name)>(src.tag())) {
@[  for field in message.field]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
                            case @(struct_name)::@(field_name):
                                status.record(
                                    rosidl_protozero::decode_status::invalid_wire_type,
                                    @(struct_name)::@(field_name),
                                    options.depth,
                                    static_cast<std::uint32_t>(start - src.data().size()));
                                src.skip();
                                break;
@[  end for]@
                            default:
                                status |= rosidl_protozero::decode_status::unknown_fields;
                                src.skip();
                                break;
                        }
                        break;
                    }
                }
            }
@[  for field in filter(is_required, message.field)]@
            if (!dst.@(naming_convention.field_flag(pkg_and_msg_name, field.name))) {
                status.record(
                    rosidl_protozero::decode_status::missing_required,
                    @(struct_name)::@(naming_convention.field(pkg_and_msg_name, field.name)),
                    options.depth);
            }
@[  end for]@
        } catch (const std::length_error &) {
            // The container refused the growth before the capacity check could
            // stop it; the bound is what it is.
            status.record(
                rosidl_protozero::decode_status::limit_exceeded,
                0,
                options.depth,
                static_cast<std::uint32_t>(start - src.data().size()));
        } catch (...) {
            // Truncated payloads and invalid wire types are reported, not thrown.
            status.record(
                rosidl_protozero::decode_status::malformed_input,
                0,
                options.depth,
                static_cast<std::uint32_t>(start - src.data().size()));
        }
@[  for field in filter(is_fixed_sequence, message.field)]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
        if (index_@(field_name) < dst.@(field_name).size()) {
            status.record(
                rosidl_protozero::decode_status::insufficient_elements,
                @(struct_name)::@(field_name),
                options.depth);
        }
@[  end for]@
        return status;
    }

    /// Decode with the default options.
    template<typename AllocatorT>
    @(naming_convention.visibility_control_public())
    rosidl_protozero::decode_status @(decode_decl_name)(
             protozero::pbf_reader src,
             @(package_name)::msg::@(struct_name)_<AllocatorT> &dst,
             const AllocatorT &alloc = AllocatorT()
    ) noexcept {
        return @(decode_decl_name)(src, dst, rosidl_protozero::decode_options{}, alloc);
    }
@[end if]@

} // namespace @(package_name)::@(namespace)

#endif // @(header_guard)
