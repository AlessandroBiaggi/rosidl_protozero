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

"""Merging of descriptor sets that may overlap."""


def merge_descriptors(
        all_fdescs,
        fdescs,
        *,
        source,
) -> None:
    """Add ``fdescs`` to ``all_fdescs`` keyed by file name.

    The adapter output and a directly passed ``.pb`` can carry the same
    descriptor. Identical copies are dropped; differing copies are an error
    because one of them would silently win.
    """
    for fdesc in fdescs:
        existing = all_fdescs.get(fdesc.name)
        if existing is not None:
            if existing.SerializeToString() == fdesc.SerializeToString():
                continue

            raise RuntimeError(
                f"Conflicting file descriptors '{fdesc.name}' in '{source}'")

        all_fdescs[fdesc.name] = fdesc
