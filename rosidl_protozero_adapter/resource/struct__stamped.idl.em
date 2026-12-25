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
@# Template source: rosidl_protozero_adapter/resource/struct__stamped.idl.em
@
@#######################################################################
@# EmPy template for the stamped struct inside a generated .idl file
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate the stamped struct for
@#  - naming_convention (IdlNamingConvention): file and identifier names
@#######################################################################
@
@{
struct_name = naming_convention.struct(pkg_and_msg_name)
stamped_struct_name = naming_convention.stamped_struct(pkg_and_msg_name)

header_field_name = naming_convention.header_field_name(message.name)
struct_field_name = naming_convention.struct_field_name(message.name)
}@
struct @(stamped_struct_name) {
    std_msgs::msg::Header @(header_field_name);
    @(package_name)::msg::@(struct_name) @(struct_field_name);
};@
