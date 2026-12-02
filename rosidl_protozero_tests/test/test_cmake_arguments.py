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

"""CMake generator-arguments JSON writer coverage.

`rosidl_protozero_write_generator_arguments()` must stay CMake 3.8 compatible,
so it cannot use `string(JSON ...)`. These tests run the real module through
`cmake -P` and parse the result, which also covers quoting.
"""

import json
import pathlib
import subprocess

CMAKE_MODULE = (
    pathlib.Path(__file__).resolve().parents[2]
    / 'rosidl_protozero_cmake'
    / 'cmake'
    / 'rosidl_protozero_write_generator_arguments.cmake'
)


def _run(tmp_path, body):
    output = tmp_path / 'arguments.json'
    script = tmp_path / 'write.cmake'
    script.write_text(
        f'include("{CMAKE_MODULE}")\n'
        f'rosidl_protozero_write_generator_arguments("{output}"\n'
        f'{body}'
        ')\n'
    )
    result = subprocess.run(
        ['cmake', '-P', str(script)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def test_writer_escapes_strings_and_omits_unset_keys(tmp_path):
    arguments = _run(
        tmp_path,
        '    PACKAGE_NAME [==[pkg "quoted" name]==]\n'
        '    OUTPUT_DIR [==[dir\\with\\backslash]==]\n'
        '    INTERFACE_TUPLES [==[a b:c d.proto]==] [==[quote"d.proto]==]\n'
        '    INCLUDE_DIR_TUPLES [==[dir with space:.]==]\n'
        '    MESSAGE_TUPLES [==[One]==] [==[Two]==]\n'
        '    DEPENDENCY_TUPLES [==[line1\nline2]==] [==[tab\there]==]\n',
    )

    assert arguments == {
        'package_name': 'pkg "quoted" name',
        'output_dir': 'dir\\with\\backslash',
        'interface_tuples': ['a b:c d.proto', 'quote"d.proto'],
        'include_dir_tuples': ['dir with space:.'],
        'message_tuples': ['One', 'Two'],
        'dependency_tuples': ['line1\nline2', 'tab\there'],
    }
    # template_dir was not passed and must not appear.
    assert 'template_dir' not in arguments
