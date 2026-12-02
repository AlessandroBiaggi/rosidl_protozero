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

from rosidl_protozero_pycommon.utils import escape, mix_dicts, not_none


def test_not_none():
    assert not_none("")
    assert not not_none(None)


def test_escape():
    assert escape("text with 'quotes'") == repr("text with 'quotes'")


def test_mix_dicts():
    assert mix_dicts(
        {"first": 1, "shared": "old"}, {"second": 2, "shared": "new"},
    ) == {"first": 1, "second": 2, "shared": "new"}
    assert mix_dicts() == {}
