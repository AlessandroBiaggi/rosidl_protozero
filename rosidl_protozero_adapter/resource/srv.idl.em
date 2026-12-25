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
// generated from rosidl_protozero_adapter/resource/srv.idl.em
// generated code does not contain a copyright notice

@
@#######################################################################
@# EmPy template for a protobuf RPC method as a ROS 2 service IDL
@#
@# Context:
@#  - package_name (string): the ROS package the interfaces belong to
@#  - service_struct_name (string): generated ROS service type name
@#  - request_name / response_name (tuple[str, ...]): protobuf type names
@#  - request / response (DescriptorProto): request and response messages
@#  - included_messages (set[str]): .idl files referenced by either message
@#  - field_flag_by_name (dict): presence flags by protobuf message name
@#######################################################################
@
@[for inc_msg in included_messages]@
#include <@(inc_msg)>
@[end for]@

module @(package_name) {
    module srv {

@TEMPLATE(
    'struct.idl.em',
    message=request,
    pkg_and_msg_name=request_name,
    field_flag_by_name=field_flag_by_name,
    idl_struct_name=service_struct_name + '_Request',
)

@TEMPLATE(
    'struct.idl.em',
    message=response,
    pkg_and_msg_name=response_name,
    field_flag_by_name=field_flag_by_name,
    idl_struct_name=service_struct_name + '_Response',
)

    };
};
