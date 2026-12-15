#!/bin/bash
set -e

# These settings come from XLeRobotROS's pinned lighter rendering stage.
# Apply them only to the camera or the renderer check.
export LD_LIBRARY_PATH="/opt/mesa-25.1.9/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LIBGL_DRIVERS_PATH=/opt/mesa-25.1.9/lib/dri
export MESA_LOADER_DRIVER_OVERRIDE=zink GALLIUM_DRIVER=zink
export ZINK_ALLOW_MISSING_EXT_MEM_FD=1
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/virtio_icd_abs.json
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/local/share/glvnd/egl_vendor.d/50_zink-mesa.json
export MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=surfaceless

exec "$@"
