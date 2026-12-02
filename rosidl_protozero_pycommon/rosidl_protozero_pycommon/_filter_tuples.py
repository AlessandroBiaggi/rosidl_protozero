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
from typing import List


def filter_tuples(
        *required: str,
        allowed: Iterable[str],
        tuples: Iterable[str],
        separator: str = ':',
) -> List[str]:
    return [
        filter_tuple(
            *required,
            allowed=allowed,
            tuple=entry,
            separator=separator,
        )
        for entry in tuples
    ]


def filter_tuple(
        *required: str,
        allowed: Iterable[str],
        tuple: str,
        separator: str = ':',
) -> str:
    """
    Return the value of a tuple, which is its last separated part.

    Any ``required`` part must match the leading parts of the tuple, so a tuple
    that points at a different file than the one being processed is rejected
    instead of silently accepted.
    """
    parts = tuple.split(separator)

    if required:
        if len(parts) <= len(required):
            raise ValueError(
                f"Invalid tuple '{tuple}': expected at least "
                f"{len(required) + 1} '{separator}' separated parts"
            )

        if parts[:len(required)] != list(required):
            raise ValueError(
                f"Invalid tuple '{tuple}': expected it to start with "
                f"'{separator.join(required)}'"
            )

        value = separator.join(parts[len(required):])
    else:
        value = parts[-1]

    allowed = list(allowed)
    if value not in allowed:
        raise ValueError(
            f"Unknown value '{value}' in tuple '{tuple}', expected one of: "
            f"{', '.join(sorted(allowed))}"
        )

    return value
