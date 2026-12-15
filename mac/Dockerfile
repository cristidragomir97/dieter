# Optional Lighter layer. Keep the standard Dieter image as the ROS runtime.
ARG DIETER_RUNTIME_IMAGE=dieter-robot:local
ARG DIETER_LIGHTER_RENDERING_IMAGE=dieter-rendering:lighter
FROM ${DIETER_LIGHTER_RENDERING_IMAGE} AS rendering
FROM ${DIETER_RUNTIME_IMAGE} AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-dri mesa-vulkan-drivers libvulkan1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=rendering /opt/mesa-25.1.9 /opt/mesa-25.1.9
COPY --from=rendering /usr/local/share/glvnd/egl_vendor.d/50_zink-mesa.json /usr/local/share/glvnd/egl_vendor.d/50_zink-mesa.json
COPY --from=rendering /usr/share/vulkan/icd.d/virtio_icd_abs.json /usr/share/vulkan/icd.d/virtio_icd_abs.json
COPY --from=rendering /usr/share/doc/xlerobot/mesa-patches/ /usr/share/doc/dieter/mesa-patches/
COPY --from=rendering /usr/local/bin/xlerobot-check-rendering /opt/dieter-check-rendering
COPY mac/rendering/LICENSE mac/rendering/PROVENANCE.md /usr/share/doc/dieter/lighter-rendering/

RUN mv /opt/dieter_ws/lib/dieter_sim/camera /opt/dieter-camera-node
COPY --chmod=755 mac/zink-env.sh /opt/dieter-zink-env
COPY --chmod=755 mac/camera-entrypoint.sh /opt/dieter_ws/lib/dieter_sim/camera
