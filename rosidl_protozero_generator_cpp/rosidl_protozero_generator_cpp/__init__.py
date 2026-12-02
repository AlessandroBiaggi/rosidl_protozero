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

from ._deduce_cpp_type import deduce_cpp_type, deduce_cpp_type_name
from ._cpp_naming_convention import CppNamingConvention

from ._generate import generate
from ._list_generated import list_generated

from ._main import main

__all__ = [
    # naming conventions
    'CppNamingConvention',
    # type deduction
    'deduce_cpp_type',
    'deduce_cpp_type_name',
    # functions
    'generate',
    'list_generated',
    # main
    'main',
]
