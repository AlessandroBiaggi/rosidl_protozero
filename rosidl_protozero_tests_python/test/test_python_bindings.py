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

"""CMake opt-in behavior for protoc-layout Python bindings."""


def test_opted_in_package_installs_proto_and_pb_bindings():
    import direct_pb2
    import optin_prebuilt_dep_pb2
    import optin_prebuilt_pb2

    direct = direct_pb2.Direct(value=17)
    assert direct_pb2.Direct.FromString(direct.SerializeToString()).value == 17

    prebuilt = optin_prebuilt_pb2.Prebuilt(numbers=[2, 4, 8])
    prebuilt.inner.value = 11
    parsed = optin_prebuilt_pb2.Prebuilt.FromString(prebuilt.SerializeToString())
    assert parsed.inner.value == 11
    assert list(parsed.numbers) == [2, 4, 8]
    assert optin_prebuilt_dep_pb2.PrebuiltDep(value=7).value == 7
