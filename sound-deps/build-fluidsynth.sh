#!/bin/sh
set -e
cd "$(dirname "$0")"
docker build -t gs-fluidsynth-min -f - . <<'DOCKERFILE'
FROM python:3.12-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends cmake g++ make git ca-certificates pkg-config && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/FluidSynth/fluidsynth.git /src
WORKDIR /src/build
RUN cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/opt/fluidsynth \
    -Denable-alsa=off -Denable-pulseaudio=off -Denable-jack=off -Denable-pipewire=off -Denable-sdl3=off -Denable-sdl2=off \
    -Denable-oss=off -Denable-dbus=off -Denable-readline=off -Denable-libsndfile=off -Denable-libinstpatch=off \
    -Denable-ladspa=off -Denable-openmp=off -Denable-network=off -Denable-ipv6=off -Denable-midishare=off -Denable-systemd=off \
 && make -j8 && make install && strip /opt/fluidsynth/bin/fluidsynth /opt/fluidsynth/lib*/libfluidsynth.so* || true

FROM python:3.12-slim
COPY --from=build /opt/fluidsynth /opt/fluidsynth
DOCKERFILE
