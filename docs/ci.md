# CI

`.github/workflows/ci.yml` builds and tests every entry of the matrix defined
there: `humble` and `jazzy`, each with the protobuf runtime its distro ships and
with a newer one. The image is `.github/ci/Dockerfile`, so any entry can be run
by hand:

```bash
docker build -f .github/ci/Dockerfile \
  --build-arg ROS_DISTRO=jazzy \
  --build-arg PROTOBUF_VERSION=5.29.5 \
  -t rosidl-protozero-ci .
docker run --rm rosidl-protozero-ci
```

`colcon test` runs the functional tests only. There is no lint gate: the ament
lint tests cannot be configured from style files (cmakelint takes only
command-line filters, and pydocstyle disregards config-file codes when ament
passes its explicit selection), so they were removed together with the flake8
and clang-format checks and their config files.

`act` replays the workflow locally. It forwards the host Docker socket into the
runner, so the workflow's `docker build` and `docker run` reach the same daemon:

```bash
act -j build-and-test \
  --matrix ros_distro:humble --matrix protobuf_version:system \
  -P ubuntu-latest=catthehacker/ubuntu:act-latest
```
