# Copyright 2026 Alessandro Biaggi
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Optional
from typing import Tuple
from typing import TypeVar

import itertools

import google.protobuf.descriptor_pb2 as descriptor_pb2

MessageName = Tuple[str, ...]
T = TypeVar('T')


def collect_messages(
        fdescs: Iterable[descriptor_pb2.FileDescriptorProto],
        *,
        make_value: Optional[Callable[
            [MessageName, descriptor_pb2.FileDescriptorProto,
             'descriptor_pb2.DescriptorProto | descriptor_pb2.EnumDescriptorProto'], T]] = None,
) -> Dict[MessageName, T]:
    """Collect every message and enum declared by ``fdescs``.

    The key is the protobuf-qualified name, including nested parents, so two
    messages with the same last part do not collide. Well-known types are
    skipped: they map onto existing ROS messages through
    ``PROTOBUF_WELL_KNOWN_TYPES_TO_IDL`` and are never generated.

    ``make_value(name, fdesc, message)`` lets a caller keep extra context, such
    as the include tuple a file came from; it defaults to returning the
    descriptor itself.
    """
    messages = {}
    for fdesc in fdescs:
        if fdesc.name.startswith('google/protobuf/'):
            continue

        proto_pkg_name = tuple(fdesc.package.split('.')) if fdesc.package else ()

        for dep_msg in itertools.chain(fdesc.message_type, fdesc.enum_type):
            _add(messages, (*proto_pkg_name, dep_msg.name), fdesc, dep_msg, make_value)

        nested_msg_stack = []
        for dep_msg in fdesc.message_type:
            nested_msg_stack.extend([(dep_msg.name, m) for m in dep_msg.nested_type])
            nested_msg_stack.extend([(dep_msg.name, m) for m in dep_msg.enum_type])

        while nested_msg_stack:
            *parent_names, dep_msg = nested_msg_stack.pop()
            msg_name = (*proto_pkg_name, *parent_names, dep_msg.name)
            _add(messages, msg_name, fdesc, dep_msg, make_value)

            if isinstance(dep_msg, descriptor_pb2.DescriptorProto):
                nested_msg_stack.extend(
                    [(*parent_names, dep_msg.name, m) for m in dep_msg.nested_type])
                nested_msg_stack.extend(
                    [(*parent_names, dep_msg.name, m) for m in dep_msg.enum_type])

    return messages


def _add(messages, name, fdesc, dep_msg, make_value):
    if name in messages:
        raise RuntimeError(f"Duplicate message '{'.'.join(name)}'")

    messages[name] = make_value(name, fdesc, dep_msg) if make_value else dep_msg
