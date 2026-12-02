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

"""Descriptor-set (.pb) package coverage.

rosidl_protozero_tests_pb compiles prebuilt.pb at configure time and passes
only the descriptor set to the generator. The adapter has no include dir to
resolve the descriptor names against, so it must fall back to the descriptor
set's own origin. Both generator trees and the installed .idl resource must
exist.
"""

import pathlib


def test_pb_only_package_installs_headers_and_resource():
    from ament_index_python import get_package_prefix, get_package_share_directory
    from ament_index_python.resources import get_resource

    share_dir = pathlib.Path(get_package_share_directory('rosidl_protozero_tests_pb'))
    include_dir = (
            pathlib.Path(get_package_prefix('rosidl_protozero_tests_pb'))
            / 'include'
            / 'rosidl_protozero_tests_pb'
            / 'rosidl_protozero_tests_pb'
    )

    msg_headers = {path.name for path in (include_dir / 'msg').glob('*.hpp')}
    pbf_headers = {path.name for path in (include_dir / 'pbf').glob('*.hpp')}

    for headers in (msg_headers, pbf_headers):
        assert {'pb_only.hpp', 'pb_inner.hpp'} <= headers

    content, _ = get_resource(
        'rosidl_protozero_interfaces', 'rosidl_protozero_tests_pb')
    idl_files = set(content.splitlines())

    assert {'msg/PbOnly.idl', 'msg/PbInner.idl'} <= idl_files

    assert (share_dir / 'prebuilt.pb').is_file()
    pkt_file = share_dir / 'rosidl_protozero_adapter__rosidl_protozero_tests_pb.pkts'
    assert pkt_file.is_file()
    rows = pkt_file.read_text().splitlines()
    assert all(not pathlib.Path(row.split(':', 1)[0]).is_absolute() for row in rows)
    assert all(
        (share_dir / row.split(':', 1)[0]).is_file()
        for row in rows
    )
