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
// generated from rosidl_protozero_generator_cpp/resource/msg__encode.hpp.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/pbf/detail/<name>__encode.hpp files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate encode() for
@#  - naming_convention (CppNamingConvention): file and identifier names
@#  - proto_types (dict): generated C++ package, namespace and struct for
@#    each protobuf type name
@#  - all_messages (dict): every message in the generation closure
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import DescriptorProto, EnumDescriptorProto, FieldDescriptorProto

from rosidl_protozero_adapter.utils import \
    is_oneof_member, \
    is_synthetic_oneof

from rosidl_protozero_generator_cpp import deduce_cpp_type, deduce_cpp_type_name

def is_required(f: FieldDescriptorProto, FD=FieldDescriptorProto) -> bool:
    return f.HasField('label') and f.label == FD.Label.LABEL_REQUIRED

header_guard = naming_convention.header_guard(package_name, 'protozero', 'detail', *pkg_and_msg_name, 'encode')

namespace = naming_convention.namespace()
struct_name = naming_convention.struct(pkg_and_msg_name)
encode_decl_name = naming_convention.encode_decl()
is_declared_decl_name = naming_convention.is_declared_decl()

includes = set()
if isinstance(message, DescriptorProto):
    for field in filter(lambda f, T=FieldDescriptorProto.Type: f.type in (T.TYPE_MESSAGE, T.TYPE_ENUM), message.field):
        field_cpp_package, field_type_name = deduce_cpp_type_name(field, proto_types)
        includes.add((field_cpp_package, field_type_name))
}@
#ifndef @(header_guard)
#define @(header_guard)

#include <cstddef>
#include <cstdint>
#include <limits>
#include <type_traits>

#include <protozero/basic_pbf_builder.hpp>
#include <protozero/types.hpp>
#include <protozero/varint.hpp>

#include <rosidl_protozero/encode_status.hpp>

#include <@(package_name)/@(naming_convention.struct_header_path(pkg_and_msg_name))>
@[if isinstance(message, EnumDescriptorProto)]@
#include <@(package_name)/@(naming_convention.struct_values_header_path(pkg_and_msg_name))>
@[else]@
#include <@(package_name)/@(naming_convention.struct_tags_header_path(pkg_and_msg_name))>
@[end if]@
#include <@(package_name)/@(naming_convention.visibility_control_header_path())>

@[for field_cpp_package, field_type_name in sorted(includes)]@
#include <@(field_cpp_package)/@(naming_convention.struct_encode_header_path(field_type_name))>
@[end for]@

namespace @(package_name)::@(namespace) {

@[if isinstance(message, EnumDescriptorProto)]@
@{  enum_field_name = naming_convention.enum_field(pkg_and_msg_name) }@
@{  declared_values = list({value.number: value for value in message.value}.values()) }@
    // ROS IDL enums are closed: a value the proto does not declare must not be
    // written, so encode() reports it instead of turning it into a wire value.
    template<typename AllocatorT>
    @(naming_convention.visibility_control_public())
    bool @(is_declared_decl_name)(
        const @(package_name)::msg::@(struct_name)_<AllocatorT> &src
    ) noexcept {
        switch (static_cast<@(struct_name)>(src.@(enum_field_name))) {
@[  for declared_value in declared_values[:-1]]@
            case @(struct_name)::@(naming_convention.enum_value(pkg_and_msg_name, declared_value.name)):
@[  end for]@
            case @(struct_name)::@(naming_convention.enum_value(pkg_and_msg_name, declared_values[-1].name)):
                return true;
            default:
                return false;
        }
    }

@[end if]@
@[if isinstance(message, EnumDescriptorProto)]@
    // An enum wrapper has no tag: its wire form is a bare varint, and protozero
    // writes those only through the buffer, never through the builder.
@[end if]@
    template<typename BufferT, typename AllocatorT>
    @(naming_convention.visibility_control_public())
    rosidl_protozero::encode_status @(encode_decl_name)(
             const @(package_name)::msg::@(struct_name)_<AllocatorT> &src,
@[if isinstance(message, EnumDescriptorProto)]@
             BufferT &dst
@[else]@
             protozero::basic_pbf_builder<BufferT, @(struct_name)> &dst
@[end if]@
    ) noexcept {
        rosidl_protozero::encode_status status{};
        try {
@[if isinstance(message, DescriptorProto)]@
@[  for oneof_idx, oneof_field in filter(
        lambda pair, pred=is_synthetic_oneof, msg=message: not pred(msg, pair[0]),
        enumerate(message.oneof_decl),
      )]@
            @(oneof_field.name in field_flag_by_name[pkg_and_msg_name] ? f"if (src.{naming_convention.field_flag(pkg_and_msg_name, oneof_field.name)}) "){
@{      oneof_field_name = naming_convention.field(pkg_and_msg_name, oneof_field.name) }@
@{      _, oneof_cpp_type, _, _, _, _, _, _ = deduce_cpp_type(oneof_field, proto_types) }@
                switch (src.@(oneof_field_name)) {
@[      for field in filter(lambda f, idx=oneof_idx: f.HasField('oneof_index') and f.oneof_index == idx, message.field)]@
@{          field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
@{          field_cpp_package, field_cpp_type, _, field_pbf_type, _, field_pbf_adder, _, _ = deduce_cpp_type(field, proto_types) }@
                    case static_cast<@(oneof_cpp_type)>(@(package_name)::msg::@(struct_name)::@(naming_convention.field_number(pkg_and_msg_name, field.name))): {
@[          if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{              field_pbf_package, field_pbf_name_parts = deduce_cpp_type_name(field, proto_types) }@
@{              field_pkg_and_msg_name = '::'.join((field_pbf_package, namespace, *field_pbf_name_parts)) }@
                        {
                            protozero::basic_pbf_builder<BufferT, @(field_pkg_and_msg_name)> sub{dst, @(struct_name)::@(field_name)};
                            status |= @(field_pbf_package)::@(namespace)::@(encode_decl_name)(src.@(field_name), sub);
                        }
@[          elif field.type == FieldDescriptorProto.Type.TYPE_BYTES]@
                        dst.add_bytes(
                            @(struct_name)::@(field_name),
                            protozero::data_view{
                                reinterpret_cast<char const *>(src.@(field_name).data.data()),
                                src.@(field_name).data.size()});
@[          elif field.type == FieldDescriptorProto.Type.TYPE_STRING]@
                        dst.@(field_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name));
@[          else]@
@{              field_needs_cast = False }@
@[              if field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
@{                  enum_field_type = tuple(field.type_name.split('.')[1:]) }@
@{                  _, enum_cpp_type, _, enum_pbf_type, _, _, _, _ = deduce_cpp_type(all_types[enum_field_type], proto_types) }@
@{                  field_needs_cast = enum_cpp_type != enum_pbf_type }@
@{                  enum_pkg_and_msg_name = proto_types[tuple(field.type_name.split('.')[1:])] }@
@{                  enum_field_name = naming_convention.enum_field(enum_pkg_and_msg_name) }@
                        if (@(enum_pkg_and_msg_name[0])::@(namespace)::@(is_declared_decl_name)(src.@(field_name))) {
@[                  if field_needs_cast]@
                            dst.@(field_pbf_adder)(@(struct_name)::@(field_name), static_cast<@(enum_pbf_type)>(src.@(field_name).@(enum_field_name)));
@[                  else]@
                            dst.@(field_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name).@(enum_field_name));
@[                  end if]@
                        } else {
                            status.record(
                                rosidl_protozero::encode_status::invalid_enum_value,
                                @(struct_name)::@(field_name));
                        }
@[              elif field_cpp_type != field_pbf_type]@
@{                  field_needs_cast = True }@
                        using value_type = std::common_type_t<@(field_cpp_type), @(field_pbf_type)>;
                        constexpr auto min = static_cast<value_type>(std::numeric_limits<@(field_pbf_type)>::lowest());
                        constexpr auto max = static_cast<value_type>(std::numeric_limits<@(field_pbf_type)>::max());
                        const auto value = static_cast<value_type>(src.@(field_name));
                        if (min <= value && value <= max) {
                            dst.@(field_pbf_adder)(@(struct_name)::@(field_name), static_cast<@(field_pbf_type)>(src.@(field_name)));
                        } else {
                            status.record(
                                rosidl_protozero::encode_status::invalid_scalar_value,
                                @(struct_name)::@(field_name));
                        }
@[              else]@
                        dst.@(field_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name));
@[              end if]@
@[          end if]@
                        break;
                    }
@[      end for]@
                    default: {
                        // An unset oneof is legal: no member is written.
                        break;
                    }
                }
            }
@[  end for]@
@[  for field in filter(
        lambda f, pred=is_oneof_member, msg=message: not pred(f, msg),
        message.field,
      )]@
@{      field_name = naming_convention.field(pkg_and_msg_name, field.name) }@
@{      field_cpp_package, field_cpp_type, _, field_pbf_type, _, field_pbf_adder, _, packed_pbf_adder = deduce_cpp_type(field, proto_types) }@
@{      is_packable = field.type not in (FieldDescriptorProto.Type.TYPE_MESSAGE, FieldDescriptorProto.Type.TYPE_BYTES, FieldDescriptorProto.Type.TYPE_STRING) }@
@{      is_packed = is_packable and field.number in packed_fields }@
            @(field.name in field_flag_by_name[pkg_and_msg_name] ? f"if (src.{naming_convention.field_flag(pkg_and_msg_name, field.name)}) "){
@{      field_needs_cast = False }@
@[      if field.type not in (FieldDescriptorProto.Type.TYPE_MESSAGE, FieldDescriptorProto.Type.TYPE_ENUM, FieldDescriptorProto.Type.TYPE_BYTES, FieldDescriptorProto.Type.TYPE_STRING)]@
@[          if field_cpp_type != field_pbf_type]@
@{              field_needs_cast = True }@
                using value_type = std::common_type_t<@(field_cpp_type), @(field_pbf_type)>;
                constexpr auto min = static_cast<value_type>(std::numeric_limits<@(field_pbf_type)>::lowest());
                constexpr auto max = static_cast<value_type>(std::numeric_limits<@(field_pbf_type)>::max());
@[          end if]@
@[      elif field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
@{          enum_field_type = tuple(field.type_name.split('.')[1:]) }@
@{          _, enum_cpp_type, _, enum_pbf_type, _, _, _, _ = deduce_cpp_type(all_types[enum_field_type], proto_types) }@
@{          field_needs_cast = enum_cpp_type != enum_pbf_type }@
@{          enum_pkg_and_msg_name = proto_types[enum_field_type] }@
@{          enum_field_name = naming_convention.enum_field(enum_pkg_and_msg_name) }@
@[      end if]@
@[      if field.label == FieldDescriptorProto.Label.LABEL_REPEATED]@
@[          if is_packed]@
@[              if field_needs_cast or field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
                {
                    std::vector<@(field_pbf_type)> values;
                    values.reserve(src.@(field_name).size());
                    rosidl_protozero::encode_status field_status{};
                    for (auto const & element : src.@(field_name)) {
@[                  if field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
                        if (@(enum_pkg_and_msg_name[0])::@(namespace)::@(is_declared_decl_name)(element)) {
                            values.push_back(static_cast<@(field_pbf_type)>(element.@(enum_field_name)));
                        } else {
                            field_status.record(
                                rosidl_protozero::encode_status::invalid_enum_value,
                                @(struct_name)::@(field_name));
                        }
@[                  elif field_needs_cast]@
                        const auto value = static_cast<value_type>(element);
                        if (min <= value && value <= max) {
                            values.push_back(static_cast<@(field_pbf_type)>(element));
                        } else {
                            field_status.record(
                                rosidl_protozero::encode_status::invalid_scalar_value,
                                @(struct_name)::@(field_name));
                        }
@[                  else]@
                        values.push_back(static_cast<@(field_pbf_type)>(element));
@[                  end if]@
                    }
                    if (!values.empty()) {
                        dst.@(packed_pbf_adder)(@(struct_name)::@(field_name), values.begin(), values.end());
                    }
                    status |= field_status;
                }
@[              else]@
                if (!src.@(field_name).empty()) {
                    dst.@(packed_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name).begin(), src.@(field_name).end());
                }
@[              end if]@
@[          else]@
                rosidl_protozero::encode_status field_status{};
                for (auto it = src.@(field_name).cbegin();
                    it != src.@(field_name).cend(); ++it) {
@[              if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{                  field_pbf_package, field_pbf_name_parts = deduce_cpp_type_name(field, proto_types) }@
@{                  field_pkg_and_msg_name = '::'.join((field_pbf_package, namespace, *field_pbf_name_parts)) }@
                    {
                        protozero::basic_pbf_builder<BufferT, @(field_pkg_and_msg_name)> sub{dst, @(struct_name)::@(field_name)};
                        field_status |= @(field_pbf_package)::@(namespace)::@(encode_decl_name)(*it, sub);
                    }
@[              elif field.type == FieldDescriptorProto.Type.TYPE_BYTES]@
                    dst.add_bytes(
                        @(struct_name)::@(field_name),
                        protozero::data_view{
                            reinterpret_cast<char const *>(it->data.data()), it->data.size()});
@[              elif field.type == FieldDescriptorProto.Type.TYPE_STRING]@
                    dst.@(field_pbf_adder)(@(struct_name)::@(field_name), *it);
@[              else]@
@[                  if field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
                    if (@(enum_pkg_and_msg_name[0])::@(namespace)::@(is_declared_decl_name)(*it)) {
@[                      if field_needs_cast]@
                        dst.@(field_pbf_adder)(@(struct_name)::@(field_name), static_cast<@(enum_pbf_type)>(it->@(enum_field_name)));
@[                      else]@
                        dst.@(field_pbf_adder)(@(struct_name)::@(field_name), it->@(enum_field_name));
@[                      end if]@
                    } else {
                        field_status.record(
                            rosidl_protozero::encode_status::invalid_enum_value,
                            @(struct_name)::@(field_name));
                    }
@[                  elif field_needs_cast]@
                    const auto value = static_cast<value_type>(*it);
                    if (min <= value && value <= max) {
                        dst.@(field_pbf_adder)(@(struct_name)::@(field_name), static_cast<@(field_pbf_type)>(*it));
                    } else {
                        field_status.record(
                            rosidl_protozero::encode_status::invalid_scalar_value,
                            @(struct_name)::@(field_name));
                    }
@[                  else]@
                    dst.@(field_pbf_adder)(@(struct_name)::@(field_name), *it);
@[                  end if]@
@[              end if]@
                }
                status |= field_status;
@[          end if]@
@[      else]@
@[          if field.type == FieldDescriptorProto.Type.TYPE_MESSAGE]@
@{              field_pbf_package, field_pbf_name_parts = deduce_cpp_type_name(field, proto_types) }@
@{              field_pkg_and_msg_name = '::'.join((field_pbf_package, namespace, *field_pbf_name_parts)) }@
                {
                    protozero::basic_pbf_builder<BufferT, @(field_pkg_and_msg_name)> sub{dst, @(struct_name)::@(field_name)};
                    status |= @(field_pbf_package)::@(namespace)::@(encode_decl_name)(src.@(field_name), sub);
                }
@[          elif field.type == FieldDescriptorProto.Type.TYPE_BYTES]@
                dst.add_bytes(
                    @(struct_name)::@(field_name),
                    protozero::data_view{
                        reinterpret_cast<char const *>(src.@(field_name).data.data()),
                        src.@(field_name).data.size()});
@[          elif field.type == FieldDescriptorProto.Type.TYPE_STRING]@
                dst.@(field_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name));
@[          else]@
@[              if field.type == FieldDescriptorProto.Type.TYPE_ENUM]@
                if (@(enum_pkg_and_msg_name[0])::@(namespace)::@(is_declared_decl_name)(src.@(field_name))) {
@[                  if field_needs_cast]@
                    dst.@(field_pbf_adder)(@(struct_name)::@(field_name), static_cast<@(enum_pbf_type)>(src.@(field_name).@(enum_field_name)));
@[                  else]@
                    dst.@(field_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name).@(enum_field_name));
@[                  end if]@
                } else {
                    status.record(
                        rosidl_protozero::encode_status::invalid_enum_value,
                        @(struct_name)::@(field_name));
                }
@[              elif field_needs_cast]@
                const auto value = static_cast<value_type>(src.@(field_name));
                if (min <= value && value <= max) {
                    dst.@(field_pbf_adder)(@(struct_name)::@(field_name), static_cast<@(field_pbf_type)>(src.@(field_name)));
                } else {
                    status.record(
                        rosidl_protozero::encode_status::invalid_scalar_value,
                        @(struct_name)::@(field_name));
                }
@[              else]@
                dst.@(field_pbf_adder)(@(struct_name)::@(field_name), src.@(field_name));
@[              end if]@
@[          end if]@
@[      end if]@
            }
@[  end for]@
@[  for field in filter(is_required, message.field)]@
            if (!src.@(naming_convention.field_flag(pkg_and_msg_name, field.name))) {
                status.record(
                    rosidl_protozero::encode_status::missing_required,
                    @(struct_name)::@(naming_convention.field(pkg_and_msg_name, field.name)));
            }
@[  end for]@
@[elif isinstance(message, EnumDescriptorProto)]@
@{  enum_field_name = naming_convention.enum_field(pkg_and_msg_name) }@
@{  _, field_cpp_type, _, field_pbf_type, _, field_pbf_adder, _, _ = deduce_cpp_type(message, proto_types) }@
            if (@(is_declared_decl_name)(src)) {
                protozero::add_varint_to_buffer(
                    &dst,
                    static_cast<std::uint64_t>(static_cast<@(field_pbf_type)>(src.@(enum_field_name))));
            } else {
                status |= rosidl_protozero::encode_status::invalid_enum_value;
            }
@[else]@
@{  raise RuntimeError(f"Unsupported message type: '{message}'") }@
@[end if]@
        } catch (...) {
            // A writer failure (for example a buffer that cannot grow) leaves
            // the message incomplete.
            status |= rosidl_protozero::encode_status::writer_error;
        }
        return status;
    }

} // namespace @(package_name)::@(namespace)

#endif // @(header_guard)
