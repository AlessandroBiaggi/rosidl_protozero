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

import pytest
from google.protobuf import descriptor_pb2

from rosidl_protozero_pycommon import (
    CaseStyle,
    NamingConvention,
    TemplateContext,
    collect_messages,
    filter_messages,
    filter_tuple,
    filter_tuples,
    to_camel_case,
    to_case_style,
    to_pascal_case,
    to_snake_case,
)


@pytest.mark.parametrize(
    ('text', 'convert', 'expected'),
    [
        ('hello_world', to_camel_case, 'helloWorld'),
        ('hello_world', to_pascal_case, 'HelloWorld'),
        ('HelloWorld', to_snake_case, 'hello_world'),
    ],
)
def test_case_style_conversions(text, convert, expected):
    assert convert(text) == expected


def test_to_case_style_dispatches_by_enum():
    assert to_case_style('hello_world', CaseStyle.camel) == 'helloWorld'
    assert to_case_style('hello_world', CaseStyle.pascal) == 'HelloWorld'
    assert to_case_style('HelloWorld', CaseStyle.snake) == 'hello_world'


def test_filter_tuple_and_tuples():
    assert filter_tuple('base.proto', allowed=['A', 'B'], tuple='base.proto:A') == 'A'
    assert filter_tuple(allowed=['A'], tuple='prefix::A', separator=':') == 'A'
    assert filter_tuples(
        'base.proto', allowed=['A', 'B'], tuples=['base.proto:A', 'base.proto:B'],
    ) == ['A', 'B']

    with pytest.raises(ValueError, match='at least 2'):
        filter_tuple('base.proto', allowed=['A'], tuple='base.proto')
    with pytest.raises(ValueError, match='Unknown value'):
        filter_tuple(allowed=['A'], tuple='B')


def _file_descriptor():
    file_descriptor = descriptor_pb2.FileDescriptorProto(
        name='messages.proto',
        package='example',
    )
    outer = file_descriptor.message_type.add(name='Outer')
    outer.nested_type.add(name='Inner')
    outer.enum_type.add(name='State')
    file_descriptor.enum_type.add(name='TopState')
    return file_descriptor


def test_collect_messages_includes_nested_messages_and_enums():
    messages = collect_messages([_file_descriptor()])

    assert set(messages) == {
        ('example', 'Outer'),
        ('example', 'TopState'),
        ('example', 'Outer', 'Inner'),
        ('example', 'Outer', 'State'),
    }


def test_collect_messages_skips_well_known_types_and_supports_callback():
    descriptor = _file_descriptor()
    descriptor.name = 'google/protobuf/any.proto'
    assert collect_messages([descriptor]) == {}

    descriptor.name = 'messages.proto'
    messages = collect_messages(
        [descriptor],
        make_value=lambda name, file, message: '.'.join(name),
    )
    assert messages[('example', 'Outer', 'Inner')] == 'example.Outer.Inner'


def test_collect_messages_rejects_duplicate_qualified_names():
    with pytest.raises(RuntimeError, match="Duplicate message 'example.Outer'"):
        collect_messages([_file_descriptor(), _file_descriptor()])


def test_filter_messages_keeps_referenced_messages():
    descriptor = descriptor_pb2.FileDescriptorProto(
        name='messages.proto',
        package='example',
    )
    root = descriptor.message_type.add(name='Root')
    root.field.add(
        name='child',
        number=1,
        type=descriptor_pb2.FieldDescriptorProto.TYPE_MESSAGE,
        type_name='.example.Child',
    )
    child = descriptor.message_type.add(name='Child')
    all_messages = collect_messages([descriptor])

    assert filter_messages(all_messages, ['messages.proto:Root']) == {
        ('example', 'Root'): root,
        ('example', 'Child'): child,
    }
    assert filter_messages(all_messages) == all_messages


def test_naming_convention_constant_omits_none_and_uses_glue():
    assert NamingConvention.constant('pkg', None, 'message', 'FIELD') == 'pkg__message__FIELD'
    assert NamingConvention.constant('pkg', 'message', glue='_') == 'pkg_message'


def test_template_context_evaluates_and_expands_template(tmp_path):
    template = tmp_path / 'template.em'
    template.write_text('Hello @(name)!')
    context = TemplateContext(resolve_paths=[tmp_path])

    assert context.evaluate_template('template.em', {'name': 'World'}, None) == 'Hello World!'

    output = tmp_path / 'generated' / 'output.txt'
    context.expand_template('template.em', output, {'name': 'ROS'})
    assert output.read_text() == 'Hello ROS!'
