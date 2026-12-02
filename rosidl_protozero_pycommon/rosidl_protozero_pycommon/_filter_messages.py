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

from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import Tuple

from google.protobuf.descriptor_pb2 import DescriptorProto, EnumDescriptorProto

MessageName = Tuple[str, ...]


def filter_messages(
        messages: Dict[MessageName, 'DescriptorProto | EnumDescriptorProto'],
        message_tuples: Iterable[str] = None,
) -> Dict[MessageName, 'DescriptorProto | EnumDescriptorProto']:
    """
    Select the messages named by ``message_tuples`` and what they reference.

    A tuple is ``[<prefix>:]<MessageName>``: the message name is its last
    ``:`` separated part, so the tuples built by
    rosidl_protozero_generate_interfaces() can be passed through unchanged.

    A bare name selects every message whose last component matches; a dotted
    name matches that suffix of the full protobuf name, so ``Outer.Inner``
    selects the nested message and ``Inner`` alone is rejected as ambiguous
    when both ``Inner`` and ``Outer.Inner`` exist.

    Messages referenced by a selected message are always kept, transitively.
    A field whose type was filtered out would otherwise generate a header that
    includes a header nobody generates.
    """
    if not message_tuples:
        return dict(messages)

    selected_names = set()
    for message_tuple in message_tuples:
        request = message_tuple.rsplit(':', 1)[-1]
        parts = tuple(request.split('.'))

        candidates = [
            key for key in messages
            if len(key) >= len(parts) and key[-len(parts):] == parts
        ]

        if not candidates:
            raise ValueError(
                f"Unknown value '{request}' in tuple '{message_tuple}', "
                f"expected one of: {', '.join(sorted('.'.join(key) for key in messages))}"
            )

        if len(candidates) > 1:
            raise ValueError(
                f"Ambiguous value '{request}' in tuple '{message_tuple}', "
                f"matches: {', '.join(sorted('.'.join(key) for key in candidates))}"
            )

        selected_names.update(candidates)

    selected = {
        key: message
        for key, message in messages.items()
        if key in selected_names
    }

    queue = list(selected)
    while queue:
        key = queue.pop()
        for reference in _referenced_messages(selected[key]):
            if reference in messages and reference not in selected:
                selected[reference] = messages[reference]
                queue.append(reference)

    return selected


def _referenced_messages(
        message: 'DescriptorProto | EnumDescriptorProto',
) -> Iterator[MessageName]:
    if not isinstance(message, DescriptorProto):
        return

    for field in message.field:
        if field.type_name:
            # Fully qualified and dot prefixed, e.g. '.pkg.Msg'.
            yield tuple(field.type_name.split('.')[1:])
