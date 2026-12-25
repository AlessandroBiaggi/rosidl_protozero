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

from typing import Iterable
from typing import Tuple

import pathlib
import shutil
import subprocess
import sys
import tempfile

from ament_index_python import get_package_share_directory

import google.protobuf.descriptor_pb2 as descriptor_pb2
import google.protobuf.descriptor as descriptor

from rosidl_protozero.options_pb2 import rosidl_field
from rosidl_protozero_pycommon import \
    TemplateContext, \
    collect_messages, \
    filter_messages

from ._idl_naming_convention import IdlNamingConvention
from ._validate import \
    check_generated_names, \
    check_oneof_discriminators, \
    check_recursion
from .utils import \
    PROTOBUF_WELL_KNOWN_TYPES_TO_IDL, \
    check_well_known_type_supported, \
    fields_with_presence


def _proto3_optional_arguments() -> list:
    """protoc before 3.15 only accepts proto3 optional fields behind a flag."""
    try:
        result = subprocess.run(
            ['protoc', '--version'], capture_output=True, text=True, check=True)
        version = result.stdout.strip().split()[-1]
        major, minor = (int(part) for part in version.split('.')[:2])
    except Exception:
        return []

    if (major, minor) < (3, 15):
        return ['--experimental_allow_proto3_optional']

    return []


def _unsupported_construct(proto_file: str, construct: str) -> RuntimeError:
    return RuntimeError(f"Unsupported construct in '{proto_file}': {construct}")


def _check_message_supported(proto_file, message, parent_names):
    """Reject constructs the translator would otherwise drop silently."""
    path = (*parent_names, message.name)
    qualified_name = '.'.join(path)

    if message.extension:
        raise _unsupported_construct(
            proto_file,
            f"'extend' inside message '{qualified_name}' is not translated")

    for field in message.field:
        if field.type == descriptor.FieldDescriptor.TYPE_GROUP:
            raise _unsupported_construct(
                proto_file,
                f"group field '{field.name}' in message '{qualified_name}' is not translated")
        if field.HasField('default_value'):
            raise _unsupported_construct(
                proto_file,
                f"proto2 default of field '{field.name}' in message "
                f"'{qualified_name}' is not translated")

    for nested in message.nested_type:
        _check_message_supported(proto_file, nested, path)


def _check_file_supported(fdesc):
    if fdesc.extension:
        raise _unsupported_construct(fdesc.name, "'extend' at file scope is not translated")
    for message in fdesc.message_type:
        _check_message_supported(fdesc.name, message, ())

    for service in fdesc.service:
        for method in service.method:
            if method.client_streaming or method.server_streaming:
                raise _unsupported_construct(
                    fdesc.name,
                    f"streaming method '{service.name}.{method.name}' is not supported")


def _pb2_module_name(proto_name: str) -> str:
    stem = proto_name[:-len('.proto')] if proto_name.endswith('.proto') else proto_name
    # protoc turns hyphens into underscores and both '/' and '.' in a proto
    # filename into module path separators.
    parts = [part for part in stem.replace('-', '_').replace('/', '.').split('.') if part]
    return '.'.join(parts) + '_pb2'


_ADAPTER_OPTIONS_PROTO = 'rosidl_protozero/options.proto'


def _resolve_options_descriptor(options_descriptor) -> pathlib.Path:
    if options_descriptor is not None:
        return pathlib.Path(options_descriptor)
    share_dir = pathlib.Path(get_package_share_directory('rosidl_protozero_adapter'))
    return share_dir / 'proto' / 'rosidl_protozero' / 'options.pb'


def _validate_pb2_imports(
        package_name: str,
        all_fdescs: dict,
        own_descriptor_names: Iterable[str],
        dependency_pb2_modules: Iterable[str]) -> None:
    available_modules = set(dependency_pb2_modules)
    available_modules.add('rosidl_protozero.options_pb2')
    own_descriptor_names = set(own_descriptor_names)

    for name in own_descriptor_names:
        fdesc = all_fdescs[name]
        for imported in fdesc.dependency:
            if imported.startswith('google/protobuf/'):
                continue
            if imported in own_descriptor_names:
                continue

            module = _pb2_module_name(imported)
            if module in available_modules:
                continue

            raise RuntimeError(
                f"Package '{package_name}': import '{imported}' in '{fdesc.name}' "
                f"is not provided by a declared ROS dependency "
                f"(expected Python module '{module}')")


def translate(
        *,
        package_name: str,
        input_tuples: Iterable[Tuple[pathlib.Path, pathlib.Path]],
        output_dir: pathlib.Path,
        output_file: pathlib.Path,
        template_dir: pathlib.Path = None,
        include_dir_tuples: Iterable[Tuple[pathlib.Path, pathlib.Path]],
        include_tuples: Iterable[Tuple[str, pathlib.Path]] = (),
        message_tuples: Iterable[str] = None,
        python_output_dir: pathlib.Path = None,
        dependency_pb2_modules: Iterable[str] = (),
        protobuf_include_dirs: Iterable[pathlib.Path] = (),
        options_descriptor: pathlib.Path = None,
) -> Iterable[Tuple[
        Tuple[pathlib.Path, ...],
        Tuple[str, ...],
        pathlib.Path,
        pathlib.Path | None,
]]:
    message_outputs, service_outputs, _python_files = _translate_with_pb_files(
        package_name=package_name,
        input_tuples=input_tuples,
        output_dir=output_dir,
        output_file=output_file,
        template_dir=template_dir,
        include_dir_tuples=include_dir_tuples,
        include_tuples=include_tuples,
        message_tuples=message_tuples,
        python_output_dir=python_output_dir,
        dependency_pb2_modules=dependency_pb2_modules,
        protobuf_include_dirs=protobuf_include_dirs,
        options_descriptor=options_descriptor,
    )
    return [
        (path_parts, message_name, interface_file, stamped_interface_file)
        for (
                path_parts,
                _pb_file,
                message_name,
                interface_file,
                stamped_interface_file,
                _is_map_entry,
        )
        in message_outputs
    ] + [
        (proto_pkg_name, (service_name,), service_file, None)
        for proto_pkg_name, service_name, service_file in service_outputs
    ]


def _translate_with_pb_files(
        *,
        package_name: str,
        input_tuples: Iterable[Tuple[pathlib.Path, pathlib.Path]],
        output_dir: pathlib.Path,
        output_file: pathlib.Path,
        template_dir: pathlib.Path = None,
        include_dir_tuples: Iterable[Tuple[pathlib.Path, pathlib.Path]],
        include_tuples: Iterable[Tuple[str, pathlib.Path]] = (),
        message_tuples: Iterable[str] = None,
        python_output_dir: pathlib.Path = None,
        dependency_pb2_modules: Iterable[str] = (),
        protobuf_include_dirs: Iterable[pathlib.Path] = (),
        options_descriptor: pathlib.Path = None,
) -> Tuple[
        Iterable[Tuple[
            Tuple[pathlib.Path, ...],
            pathlib.Path,
            Tuple[str, ...],
            pathlib.Path,
            pathlib.Path,
        ]],
        Iterable[Tuple[Tuple[str, ...], str, pathlib.Path]],
        list,
]:
    input_tuples = list(input_tuples)
    for base_path, interface_file_path in input_tuples:
        if not base_path.is_absolute():
            raise ValueError(
                f"package_dir must be an absolute path, got '{base_path}'")
        if interface_file_path.is_absolute():
            raise ValueError(
                f"input_file must be relative to package_dir, "
                f"got '{interface_file_path}'")
    include_tuples = list(include_tuples)

    dependency_descriptors = []
    dependency_descriptor_names = set()
    for dep_pkg_name, interface_file_path in include_tuples:
        with interface_file_path.open('rb') as f:
            data = f.read()

        dep_fdescs = descriptor_pb2.FileDescriptorSet.FromString(data).file
        dependency_descriptors.append((dep_pkg_name, dep_fdescs))
        for fdesc in dep_fdescs:
            dependency_descriptor_names.add(fdesc.name)

    pb_files = []
    own_pb_files = []
    proto_files = []

    for base_path, interface_file_path in input_tuples:
        if interface_file_path.suffix == '.proto':
            proto_files.append(base_path / interface_file_path)
        elif interface_file_path.suffix == '.pb':
            entry = (pathlib.Path(base_path / interface_file_path), base_path)
            pb_files.append(entry)
            own_pb_files.append(entry)
        else:
            raise RuntimeError(f"Unsupported file extension '{interface_file_path.suffix}'")

    proto_prefix = None
    if proto_files:
        share_dir = pathlib.Path(
            get_package_share_directory('rosidl_protozero_adapter'))
        proto_prefix = ["protoc", *_proto3_optional_arguments()]

        proto_prefix.append(f"-I{share_dir / 'proto'}")

        for base_path, interface_file_path in include_dir_tuples:
            proto_prefix.append(f'-I{base_path / interface_file_path}')

        for include_dir in protobuf_include_dirs:
            proto_prefix.append(f'-I{include_dir}')

        descriptor_sets = [str(file) for file, _ in pb_files]
        descriptor_sets.extend(str(path) for _pkg, path in include_tuples)
        if descriptor_sets:
            # protoc accepts the search path only once, ':'-separated.
            proto_prefix.append(f"--descriptor_set_in={':'.join(descriptor_sets)}")

        argv = [
            *proto_prefix,
            f"--descriptor_set_out={output_file}",
            *map(str, proto_files),
        ]

        result = subprocess.run(argv, capture_output=True)
        if result.returncode != 0:
            raise RuntimeError(f"Protoc failed with return code {result.returncode}: {result.stderr.decode()}")

        pb_files.append((output_file, output_file.parent))

    all_fdescs = {}
    base_path_by_name = {}
    pb_file_by_name = {}
    own_pb_paths = {path.resolve() for path, _ in own_pb_files}
    output_path = output_file.resolve() if proto_files else None
    own_pb_descriptor_names = set()
    own_proto_descriptor_names = set()
    for pb_file, base_path in pb_files:
        with pb_file.open('rb') as f:
            data = f.read()

        resolved_pb_file = pb_file.resolve()
        is_own_pb = resolved_pb_file in own_pb_paths
        is_own_proto = output_path is not None and resolved_pb_file == output_path
        fdescs = descriptor_pb2.FileDescriptorSet.FromString(data).file
        for fdesc in fdescs:
            if fdesc.name == _ADAPTER_OPTIONS_PROTO:
                # Adapter-shipped options are never a package interface, even
                # when a self-contained .pb descriptor set embeds them.
                continue
            if is_own_pb and fdesc.name in dependency_descriptor_names:
                # An embedded copy of a declared dependency's descriptor is
                # owned by that dependency, not by this package.
                continue
            if is_own_pb:
                own_pb_descriptor_names.add(fdesc.name)
            if is_own_proto:
                own_proto_descriptor_names.add(fdesc.name)
            if fdesc.name in all_fdescs:
                if all_fdescs[fdesc.name].SerializeToString() == fdesc.SerializeToString():
                    continue

                raise RuntimeError(
                    f"Conflicting file descriptors '{fdesc.name}' in '{pb_file}'")

            all_fdescs[fdesc.name] = fdesc
            base_path_by_name[fdesc.name] = base_path
            pb_file_by_name[fdesc.name] = pb_file

    # Fail before writing anything: a construct that has no IDL mapping would
    # otherwise vanish from the generated interface. Resolve the include tuple
    # each file came from so the template can import it. A descriptor set that
    # ships without its sources has no include dir to resolve against; fall
    # back to the tuple of the .pb it came from.
    fdesc_tuple_by_name = {}
    for fdesc in all_fdescs.values():
        if fdesc.name.startswith('google/protobuf/'):
            # Well-known types map onto existing ROS messages through
            # PROTOBUF_WELL_KNOWN_TYPES_TO_IDL; never generate them here.
            continue

        _check_file_supported(fdesc)

        for path_parts in include_dir_tuples:
            if (pathlib.Path(*path_parts) / fdesc.name).is_file():
                fdesc_tuple_by_name[fdesc.name] = (*path_parts, fdesc.name)
                break
        else:
            fdesc_tuple_by_name[fdesc.name] = (base_path_by_name[fdesc.name], fdesc.name)

    if python_output_dir is not None:
        _validate_pb2_imports(
            package_name=package_name,
            all_fdescs=all_fdescs,
            own_descriptor_names=(
                own_pb_descriptor_names | own_proto_descriptor_names
            ),
            dependency_pb2_modules=dependency_pb2_modules,
        )

    field_flag_by_name = {}

    def _record_message(name, fdesc, message):
        syntax = fdesc.syntax or 'proto2'
        field_flag_by_name[name] = (
            fields_with_presence(message, syntax)
            if isinstance(message, descriptor_pb2.DescriptorProto)
            else set()
        )
        if syntax == 'proto2' and isinstance(message, descriptor_pb2.DescriptorProto):
            for field in message.field:
                if field.label not in (
                        descriptor_pb2.FieldDescriptorProto.LABEL_REQUIRED,
                        descriptor_pb2.FieldDescriptorProto.LABEL_OPTIONAL,
                ):
                    continue
                if not (
                        field.HasField('options')
                        and field.options.HasExtension(rosidl_field)
                ):
                    continue

                options = field.options.Extensions[rosidl_field]
                if options.HasField('optional'):
                    field_kind = (
                        'required'
                        if field.label == descriptor_pb2.FieldDescriptorProto.LABEL_REQUIRED
                        else 'optional'
                    )
                    qualified_field = '.'.join((*name, field.name))
                    if field_kind == 'required':
                        if options.optional:
                            warning = (
                                "proto2 required semantics win; "
                                "`(rosidl_field).optional = true` does not make it optional."
                            )
                        else:
                            warning = (
                                "proto2 required presence wins; "
                                "`(rosidl_field).optional = false` cannot clear its "
                                "`has_` flag."
                            )
                    else:
                        warning = None

                    if warning is not None:
                        print(
                            f"Warning: proto2 {field_kind} field "
                            f"'{qualified_field}': {warning}",
                            file=sys.stderr,
                        )
        return fdesc_tuple_by_name[fdesc.name], pb_file_by_name[fdesc.name], message

    all_messages = collect_messages(
        all_fdescs.values(),
        make_value=_record_message,
    )

    if template_dir is None:
        share_dir = get_package_share_directory('rosidl_protozero_adapter')
        share_dir = pathlib.Path(share_dir)
        template_dir = share_dir / 'resource'
    if not template_dir.exists():
        raise RuntimeError(f"Template directory '{template_dir}' does not exist")

    naming_convention = IdlNamingConvention()

    proto_types = PROTOBUF_WELL_KNOWN_TYPES_TO_IDL.copy()
    for pkg_and_msg_name in all_messages.keys():
        if pkg_and_msg_name in proto_types:
            raise RuntimeError(f"Duplicate message {'.'.join(pkg_and_msg_name)}")

        proto_types[pkg_and_msg_name] = package_name, 'msg', naming_convention.struct(pkg_and_msg_name)

    for dep_pkg_name, dep_fdescs in dependency_descriptors:
        for dep_msg_name in collect_messages(dep_fdescs):
            if dep_msg_name in proto_types:
                raise RuntimeError(f"Duplicate message {'.'.join(dep_msg_name)}")

            proto_types[dep_msg_name] = dep_pkg_name, 'msg', naming_convention.struct(dep_msg_name)

    # The checks cover every message in the descriptor set, including the ones
    # MESSAGE_TUPLES filters out: their names are still live in proto_types.
    all_message_descriptors = {
        name: message for name, (_, _, message) in all_messages.items()
    }
    check_generated_names(
        all_message_descriptors, naming_convention, field_flag_by_name)
    check_recursion(all_message_descriptors)
    check_oneof_discriminators(all_message_descriptors)

    # Select the .idl files to emit; proto_types keeps every message so that a
    # selected message still resolves the types it references.
    if message_tuples:
        selected_messages = filter_messages(
            {key: message for key, (_, _, message) in all_messages.items()},
            message_tuples,
        )
        all_messages = {
            key: value
            for key, value in all_messages.items()
            if key in selected_messages
        }

    template_ctx = TemplateContext(
        resolve_paths=[template_dir],
        globals={
            'package_name': package_name,
            'naming_convention': naming_convention,
            'proto_types': proto_types,
            'field_flag_by_name': field_flag_by_name,
        },
    )

    output_paths_names_and_files = []
    for pkg_and_msg_name, (path_parts, pb_file, message) in all_messages.items():
        included_messages = set()
        if isinstance(message, descriptor_pb2.DescriptorProto):
            for field in message.field:
                if field.type in (descriptor.FieldDescriptor.TYPE_MESSAGE, descriptor.FieldDescriptor.TYPE_ENUM):
                    check_well_known_type_supported(field.type_name)

                    _, *field_pkg_and_msg_name = field.type_name.split('.')
                    field_pkg_and_msg_name = tuple(field_pkg_and_msg_name)

                    if field_pkg_and_msg_name not in proto_types:
                        raise RuntimeError(f"Unknown message '{field.type_name}'")

                    included_messages.add(f"{'/'.join(proto_types[field_pkg_and_msg_name])}.idl")
                elif field.type == descriptor.FieldDescriptor.TYPE_BYTES:
                    included_messages.add('rosidl_protozero_runtime/msg/Bytes.idl')

        idl_output_file = (output_dir / 'msg' / naming_convention.struct(pkg_and_msg_name)).with_suffix('.idl')
        idl_output_file = idl_output_file.resolve().absolute()

        stamped_idl_output_file = (
            output_dir / 'msg' / naming_convention.stamped_struct(pkg_and_msg_name)
        ).with_suffix('.idl')
        stamped_idl_output_file = stamped_idl_output_file.resolve().absolute()

        ctx_locals = {
            'pkg_and_msg_name': pkg_and_msg_name,
            'included_messages': sorted(included_messages),
            'message': message,
        }

        try:
            template_ctx.expand_template(
                template_name='msg.idl.em',
                output_file=idl_output_file,
                locals=ctx_locals,
            )

            template_ctx.expand_template(
                template_name='msg_stamped.idl.em',
                output_file=stamped_idl_output_file,
                locals=ctx_locals,
            )
        except Exception as e:
            # Keep the reason in the message: it names the option or value that
            # has to change, and the traceback alone buries it.
            raise RuntimeError(f"Error processing message {message.name}: {e}") from e

        output_paths_names_and_files.append(
            (
                path_parts,
                pb_file,
                pkg_and_msg_name,
                idl_output_file,
                stamped_idl_output_file,
                isinstance(message, descriptor_pb2.DescriptorProto) and message.options.map_entry,
            ))

    service_output_files = []
    generated_service_names = set()
    for fdesc in all_fdescs.values():
        if fdesc.name.startswith('google/protobuf/'):
            continue

        proto_pkg_name = tuple(fdesc.package.split('.')) if fdesc.package else ()
        for service in fdesc.service:
            for method in service.method:
                request_name = tuple(method.input_type.lstrip('.').split('.'))
                response_name = tuple(method.output_type.lstrip('.').split('.'))
                if request_name not in all_message_descriptors:
                    raise RuntimeError(
                        f"Unknown request message '{method.input_type}' "
                        f"for service '{service.name}.{method.name}'")
                if response_name not in all_message_descriptors:
                    raise RuntimeError(
                        f"Unknown response message '{method.output_type}' "
                        f"for service '{service.name}.{method.name}'")

                service_struct_name = naming_convention.struct(
                    (*proto_pkg_name, service.name, method.name))
                if service_struct_name in generated_service_names:
                    raise RuntimeError(
                        f"Duplicate generated service name '{service_struct_name}'")
                generated_service_names.add(service_struct_name)

                request = all_message_descriptors[request_name]
                response = all_message_descriptors[response_name]
                included_messages = set()
                for message in (request, response):
                    for field in message.field:
                        if field.type in (
                                descriptor.FieldDescriptor.TYPE_MESSAGE,
                                descriptor.FieldDescriptor.TYPE_ENUM):
                            check_well_known_type_supported(field.type_name)
                            _, *field_name = field.type_name.split('.')
                            field_name = tuple(field_name)
                            if field_name not in proto_types:
                                raise RuntimeError(
                                    f"Unknown message '{field.type_name}'")
                            included_messages.add(
                                f"{'/'.join(proto_types[field_name])}.idl")
                        elif field.type == descriptor.FieldDescriptor.TYPE_BYTES:
                            included_messages.add(
                                'rosidl_protozero_runtime/msg/Bytes.idl')

                service_output_file = (
                    output_dir / 'srv' / service_struct_name).with_suffix('.idl')
                service_output_file = service_output_file.resolve().absolute()
                try:
                    template_ctx.expand_template(
                        template_name='srv.idl.em',
                        output_file=service_output_file,
                        locals={
                            'service_struct_name': service_struct_name,
                            'request_name': request_name,
                            'response_name': response_name,
                            'request': request,
                            'response': response,
                            'included_messages': sorted(included_messages),
                            'field_flag_by_name': field_flag_by_name,
                        },
                    )
                except Exception as e:
                    raise RuntimeError(
                        f"Error processing service {service.name}.{method.name}: {e}") from e
                service_output_files.append(
                    (proto_pkg_name, service_struct_name, service_output_file))

    python_files = []
    if python_output_dir is not None:
        python_output_dir = pathlib.Path(python_output_dir)
        python_output_dir.parent.mkdir(parents=True, exist_ok=True)
        staging_dir = pathlib.Path(tempfile.mkdtemp(
            prefix=f'.{python_output_dir.name}-',
            dir=str(python_output_dir.parent),
        ))
        try:
            if proto_files:
                argv = [
                    *proto_prefix,
                    f"--python_out={staging_dir}",
                    *map(str, proto_files),
                ]
                result = subprocess.run(argv, capture_output=True)
                if result.returncode != 0:
                    raise RuntimeError(
                        f"Protoc failed with return code {result.returncode}: "
                        f"{result.stderr.decode()}")

            pb_python_names = sorted(
                name for name in own_pb_descriptor_names
                if not name.startswith('google/protobuf/')
                and name not in own_proto_descriptor_names
            )
            if pb_python_names:
                descriptor_sets = [str(file) for file, _ in own_pb_files]
                if proto_files:
                    descriptor_sets.append(str(output_file))
                descriptor_sets.extend(str(path) for _pkg, path in include_tuples)
                options_pb = _resolve_options_descriptor(options_descriptor)
                if not options_pb.is_file():
                    raise RuntimeError(
                        f"Options descriptor '{options_pb}' does not exist")
                descriptor_sets.append(str(options_pb))
                descriptor_sets = list(dict.fromkeys(descriptor_sets))

                argv = ["protoc", *_proto3_optional_arguments()]
                for include_dir in protobuf_include_dirs:
                    argv.append(f'-I{include_dir}')
                argv.append(f"--descriptor_set_in={':'.join(descriptor_sets)}")
                argv.append(f"--python_out={staging_dir}")
                argv.extend(pb_python_names)

                result = subprocess.run(argv, capture_output=True)
                if result.returncode != 0:
                    raise RuntimeError(
                        f"Protoc failed with return code {result.returncode}: "
                        f"{result.stderr.decode()}")

            python_files = sorted(
                path.relative_to(staging_dir)
                for path in staging_dir.rglob('*_pb2.py')
            )
            if python_output_dir.exists():
                for stale_file in python_output_dir.rglob('*_pb2.py'):
                    stale_file.unlink()
            python_output_dir.mkdir(parents=True, exist_ok=True)
            for relative_path in python_files:
                destination = python_output_dir / relative_path
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(staging_dir / relative_path, destination)
        finally:
            shutil.rmtree(staging_dir, ignore_errors=True)

    return output_paths_names_and_files, service_output_files, python_files
