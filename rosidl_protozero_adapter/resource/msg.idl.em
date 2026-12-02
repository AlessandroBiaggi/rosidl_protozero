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
// generated from rosidl_protozero_adapter/resource/msg.idl.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for generating <package>/msg/<Name>.idl files
@#
@# Context:
@#  - package_name (string): the package the interfaces belong to
@#  - pkg_and_msg_name (tuple[str, ...]): protobuf-qualified name of the
@#    message or enum
@#  - message (DescriptorProto or EnumDescriptorProto): the descriptor to
@#    generate the interface for
@#  - included_messages (set[str]): .idl files the interface imports
@#  - naming_convention (IdlNamingConvention): file and identifier names
@#  - proto_types (dict): generated ROS package, namespace and struct for
@#    each protobuf type name
@#######################################################################
@
@[for inc_msg in included_messages]@
#include <@(inc_msg)>
@[end for]@

module @(package_name) {
    module msg {

@TEMPLATE(
    'struct__constants.idl.em',
    message=message,
    struct_name=naming_convention.struct(pkg_and_msg_name),
)

@TEMPLATE(
    'struct.idl.em',
    message=message,
    pkg_and_msg_name=pkg_and_msg_name,
    field_flag_by_name=field_flag_by_name,
)

    };
};
