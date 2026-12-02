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

"""Checks for schemas whose generated interfaces cannot be represented.

The translator flattens nested names and generates extra structs, members and
constants. Two proto symbols can therefore map onto the same generated name;
the IDL parser accepts the duplicate and the C++ generator then fails with an
error far away from the .proto. Every check here runs before anything is
written, so the failure names the offending symbols.
"""

from google.protobuf.descriptor_pb2 import \
    DescriptorProto, \
    EnumDescriptorProto, \
    FieldDescriptorProto

from rosidl_protozero.options_pb2 import rosidl_oneof

from ._deduce_idl_type import IDL_INTEGER_RANGES, ROSIDL_FIELD_TYPE
from .utils import is_synthetic_oneof


def _qualified(message_name):
    return '.'.join(message_name)


def _record(entries, name, source):
    entries.setdefault(name, []).append(source)


def _duplicates(entries):
    """Return one line per generated name claimed by more than one source."""
    return [
        "  '{}' <- {}".format(name, ', '.join(sources))
        for name, sources in entries.items()
        if len(sources) > 1
    ]


def _check_struct_names(all_messages, naming_convention):
    entries = {}
    for message_name in all_messages:
        _record(
            entries,
            naming_convention.struct(message_name),
            "struct of '{}'".format(_qualified(message_name)),
        )
        _record(
            entries,
            naming_convention.stamped_struct(message_name),
            "stamped struct of '{}'".format(_qualified(message_name)),
        )

    return _duplicates(entries)


def _check_members(message_name, message, naming_convention, presence_fields):
    entries = {}
    scope = _qualified(message_name)

    for oneof in message.oneof_decl:
        if oneof.name in presence_fields:
            _record(
                entries,
                naming_convention.field_flag(message_name, oneof.name),
                "presence flag of oneof '{}' in '{}'".format(oneof.name, scope),
            )

    for index, oneof in enumerate(message.oneof_decl):
        if not is_synthetic_oneof(message, index):
            _record(
                entries,
                naming_convention.field(message_name, oneof.name),
                "discriminator of oneof '{}' in '{}'".format(oneof.name, scope),
            )

    for field in message.field:
        if field.name in presence_fields:
            _record(
                entries,
                naming_convention.field_flag(message_name, field.name),
                "presence flag of field '{}' in '{}'".format(field.name, scope),
            )
        _record(
            entries,
            naming_convention.field(message_name, field.name),
            "field '{}' in '{}'".format(field.name, scope),
        )

    return _duplicates(entries)


def _check_constants(message_name, message, naming_convention):
    entries = {}
    scope = _qualified(message_name)

    if isinstance(message, EnumDescriptorProto):
        for value in message.value:
            _record(
                entries,
                naming_convention.enum_value(message_name, value.name),
                "enum value '{}' in '{}'".format(value.name, scope),
            )
        return _duplicates(entries)

    for field in message.field:
        _record(
            entries,
            naming_convention.field_number(message_name, field.name),
            "field '{}' in '{}'".format(field.name, scope),
        )

    for index, oneof in enumerate(message.oneof_decl):
        if is_synthetic_oneof(message, index):
            continue
        for field in message.field:
            if field.HasField('oneof_index') and field.oneof_index == index:
                _record(
                    entries,
                    naming_convention.oneof_value(
                        message_name, oneof.name, field.name),
                    "oneof member '{}' of '{}' in '{}'".format(
                        field.name, oneof.name, scope),
                )

    return _duplicates(entries)


def _check_stamped_members(message_name, message, naming_convention):
    entries = {
        naming_convention.header_field_name(message_name): ["std_msgs Header"],
    }
    _record(
        entries,
        naming_convention.struct_field_name(message.name),
        "wrapped '{}'".format(_qualified(message_name)),
    )
    return _duplicates(entries)


def check_generated_names(all_messages, naming_convention, field_flag_by_name):
    """Reject names the templates would emit twice.

    `all_messages` maps a proto-qualified name to its descriptor and covers
    every message and enum in the descriptor set, selected or not, so the
    result does not depend on `MESSAGE_TUPLES`.
    """
    conflicts = []

    struct_conflicts = _check_struct_names(all_messages, naming_convention)
    if struct_conflicts:
        conflicts.append('Generated struct names:')
        conflicts.extend(struct_conflicts)

    member_conflicts = []
    constant_conflicts = []
    stamped_conflicts = []
    for message_name, message in all_messages.items():
        if isinstance(message, DescriptorProto):
            member_conflicts.extend(
                _check_members(
                    message_name, message, naming_convention,
                    field_flag_by_name[message_name]))
        constant_conflicts.extend(
            _check_constants(message_name, message, naming_convention))
        stamped_conflicts.extend(
            _check_stamped_members(message_name, message, naming_convention))

    if member_conflicts:
        conflicts.append('Generated struct members:')
        conflicts.extend(member_conflicts)
    if constant_conflicts:
        conflicts.append('Generated constants:')
        conflicts.extend(constant_conflicts)
    if stamped_conflicts:
        conflicts.append('Generated stamped struct members:')
        conflicts.extend(stamped_conflicts)

    if conflicts:
        raise RuntimeError(
            'Generated name collisions:\n{}'.format('\n'.join(conflicts)))


def _message_graph(all_messages):
    graph = {}
    for message_name, message in all_messages.items():
        if not isinstance(message, DescriptorProto):
            continue

        targets = []
        for field in message.field:
            if field.type != FieldDescriptorProto.TYPE_MESSAGE:
                continue
            if field.label == FieldDescriptorProto.LABEL_REPEATED:
                continue

            target = tuple(field.type_name.lstrip('.').split('.'))
            if target in all_messages:
                targets.append(target)

        graph[message_name] = targets

    return graph


def check_recursion(all_messages):
    """Reject singular message cycles.

    ROS interfaces hold message members by value, so `message A { B b; }` plus
    `message B { A a; }` has no finite C++ representation. Repeated fields are
    indirection and stay allowed.
    """
    graph = _message_graph(all_messages)
    state = {}
    stack = []
    stack_index = {}

    def visit(node):
        state[node] = 1
        stack_index[node] = len(stack)
        stack.append(node)

        for target in graph.get(node, ()):
            if state.get(target, 0) == 0:
                visit(target)
            elif state[target] == 1:
                cycle = stack[stack_index[target]:] + [target]
                raise RuntimeError(
                    "Recursive message '{}' cannot be represented: {} "
                    '(only repeated fields may be recursive)'.format(
                        _qualified(target),
                        ' -> '.join(_qualified(name) for name in cycle),
                    ))

        stack.pop()
        stack_index.pop(node)
        state[node] = 2

    for message_name in graph:
        if state.get(message_name, 0) == 0:
            visit(message_name)


def check_oneof_discriminators(all_messages):
    """Reject oneof field numbers the discriminator type cannot hold.

    The discriminator is a single integer member and every member number also
    becomes a constant and a `case` label, so a narrowed type turns a valid
    proto field number into a compile error in the generated C++.
    """
    for message_name, message in all_messages.items():
        if not isinstance(message, DescriptorProto):
            continue

        for index, oneof in enumerate(message.oneof_decl):
            if is_synthetic_oneof(message, index):
                continue

            idl_type = 'uint32'
            if oneof.HasField('options') and oneof.options.HasExtension(rosidl_oneof):
                opts = oneof.options.Extensions[rosidl_oneof]
                if opts.HasField('type'):
                    idl_type = ROSIDL_FIELD_TYPE[opts.type]

            bounds = IDL_INTEGER_RANGES.get(idl_type)
            if bounds is None:
                # A non-integer discriminator is rejected when the type is
                # deduced; nothing to range-check here.
                continue

            minimum, maximum = bounds
            for field in message.field:
                if not (field.HasField('oneof_index') and field.oneof_index == index):
                    continue
                if minimum <= field.number <= maximum:
                    continue

                raise RuntimeError(
                    "Oneof '{}' discriminator type '{}' cannot hold field "
                    "number {} (member '{}' in '{}'); select a wider type with "
                    '(rosidl_protozero.rosidl_oneof).type'.format(
                        oneof.name,
                        idl_type,
                        field.number,
                        field.name,
                        _qualified(message_name),
                    ))
