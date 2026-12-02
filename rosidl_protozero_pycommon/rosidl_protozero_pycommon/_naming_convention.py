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

from abc import ABC, abstractmethod

from .utils import not_none


class NamingConvention(ABC):
    @abstractmethod
    def struct(self, message_name: str) -> str:
        pass

    @abstractmethod
    def field(self, message_name: str, field_name: str) -> str:
        pass

    @staticmethod
    def constant(
            *components: Iterable[str or None],
            glue: str = '__',
    ) -> str:
        return glue.join(filter(not_none, components))
