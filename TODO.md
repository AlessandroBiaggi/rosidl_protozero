# Todo

Remaining work on rosidl_protozero. None of it blocks building or using the
tree as it stands; each entry closes a gap in hardening, tooling, feature
completeness or release practice.

## Open

- **Fuzzing and sanitizers.** A libFuzzer harness around `decode()` seeded with
  the interop-tool hex payloads, plus ASan/UBSan builds in CI. The decoder is
  the part that eats untrusted bytes.
- **Linting.** Both the ament lint tests and the CI flake8/clang-format checks
  are gone: the stock hooks define rules this tree does not follow (`if (`
  spacing, docstring layout), and neither `ament_lint_cmake` nor `ament_pep257`
  accepts a project style file. Add a gate back if a config-file route appears,
  or conform the code first.
- **Stamped wrapper opt-out.** Every message gets a `<Message>Stamped` wrapper.
  Add a per-message option to skip it for schemas that never publish one.
- **C++/IDL keyword field names.** The adapter validates names it generates, but
  a field named `delete` or `union` still reaches `rosidl_generator_cpp` and
  produces uncompilable members. Rejecting keywords belongs in rosidl.
- **Release mechanics.** No tags, no `CHANGELOG`, no stated version policy.
- **Python codecs.** Only C++ has `encode()`/`decode()`; Python users get the
  ROS message and nothing else.
- **Streaming services.** Protobuf client- and server-streaming RPCs are
  rejected; map them to ROS 2 actions or another streaming interface.
- **Proto2 field defaults.** Support `[default = ...]` instead of rejecting
  proto2 fields that declare them. The adapter currently rejects these defaults.
- **Benchmarks.** No numbers for encode/decode throughput or allocation
  behaviour, so no regression baseline.
