# One image per (ROS distro, protobuf runtime) pair. The workflow passes both as
# build arguments; to run an entry by hand:
#
#   docker build -f .github/ci/Dockerfile -t rosidl-protozero-ci .
#   docker run --rm rosidl-protozero-ci
#
# ROS_DISTRO picks the base image, PROTOBUF_VERSION=system keeps the python3
# protobuf the distro ships.
ARG ROS_DISTRO=humble
FROM ros:${ROS_DISTRO}

ARG ROS_DISTRO
ARG PROTOBUF_VERSION=system
ENV DEBIAN_FRONTEND=noninteractive

# Toolchain shared by every matrix entry. Package dependencies come from
# rosdep below, so package.xml stays the only list to maintain.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential \
      cmake \
      git \
      libprotobuf-dev \
      protobuf-compiler \
      python3-colcon-common-extensions \
      python3-pip \
      python3-rosdep

# Not every base image ships a rosdep database, and init is not idempotent.
RUN rosdep init 2>/dev/null || true \
 && rosdep update --rosdistro "${ROS_DISTRO}"

WORKDIR /ws

# The test entrypoint changes rarely, so it gets its own layer.
COPY .github/ci/run.sh /usr/local/bin/run-ci
RUN chmod +x /usr/local/bin/run-ci

COPY . src/rosidl_protozero

RUN . "/opt/ros/${ROS_DISTRO}/setup.sh" \
 && rosdep install --from-paths src --ignore-src --rosdistro "${ROS_DISTRO}" -y \
 && rm -rf /var/lib/apt/lists/*

# Replace the distro's python protobuf with the matrix version. The adapter's
# options_pb2.py is generated from that .proto at build time, so this is also
# the runtime its bindings are loaded with. --ignore-installed is needed because
# apt's copy is a distutils install pip refuses to uninstall.
RUN if [ "${PROTOBUF_VERSION}" != "system" ]; then \
      PIP_BREAK_SYSTEM_PACKAGES=1 \
      pip3 install --no-cache-dir --ignore-installed "protobuf==${PROTOBUF_VERSION}"; \
    fi

ENTRYPOINT ["/usr/local/bin/run-ci"]
