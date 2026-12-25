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

"""Tests for the installed rosidl_protozero_adapter command line script."""

import pathlib
import subprocess
import sys

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'bin' / 'rosidl_protozero_adapter'

PACKAGE_XML = '''\
<?xml version="1.0"?>
<package format="3">
  <name>fixture_proto</name>
  <version>0.0.0</version>
  <description>fixture</description>
  <maintainer email="maintainer@example.com">maintainer</maintainer>
  <license>Apache-2.0</license>
</package>
'''

SINGLE_PROTO = '''\
syntax = "proto3";

message Single {
  int32 value = 1;
}
'''

BROKEN_PROTO = '''\
syntax = "proto3";

message Ping {
  int32 value = 1;
}

service Api {
  rpc Send (stream Ping) returns (Ping);
}
'''


def run_script(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        capture_output=True,
        text=True,
    )


def test_script_exits_zero_when_every_file_converts(tmp_path):
    (tmp_path / 'package.xml').write_text(PACKAGE_XML)
    (tmp_path / 'single.proto').write_text(SINGLE_PROTO)

    completed = run_script(tmp_path / 'single.proto')

    assert completed.returncode == 0, completed.stderr
    assert (tmp_path / 'msg' / 'Single.idl').is_file()


def test_script_exits_nonzero_when_a_file_fails(tmp_path):
    (tmp_path / 'package.xml').write_text(PACKAGE_XML)
    (tmp_path / 'broken.proto').write_text(BROKEN_PROTO)

    completed = run_script(tmp_path / 'broken.proto')

    assert completed.returncode != 0
    assert "Could not convert" in completed.stderr
