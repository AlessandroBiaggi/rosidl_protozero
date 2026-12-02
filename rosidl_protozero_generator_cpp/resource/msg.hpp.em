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
// generated from rosidl_protozero_generator_cpp/resource/msg.hpp.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/pbf/<name>.hpp files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate code for
@#  - naming_convention (CppNamingConvention): file and identifier names
@#  - proto_types (dict): generated C++ package, namespace and struct for
@#    each protobuf type name
@#  - all_messages (dict): every message in the generation closure
@#######################################################################
@
@{
from google.protobuf.descriptor_pb2 import EnumDescriptorProto

header_guard = naming_convention.header_guard(package_name, 'protozero', *pkg_and_msg_name)
}@
#ifndef @(header_guard)
#define @(header_guard)

@[if isinstance(message, EnumDescriptorProto)]@
#include <@(package_name)/@(naming_convention.struct_values_header_path(pkg_and_msg_name))>
@[else]@
#include <@(package_name)/@(naming_convention.struct_tags_header_path(pkg_and_msg_name))>
@[end if]@
#include <@(package_name)/@(naming_convention.struct_encode_header_path(pkg_and_msg_name))>
#include <@(package_name)/@(naming_convention.struct_decode_header_path(pkg_and_msg_name))>
#include <@(package_name)/@(naming_convention.struct_clear_header_path(pkg_and_msg_name))>

#endif // @(header_guard)
