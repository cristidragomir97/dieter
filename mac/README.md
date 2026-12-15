# GPU RGB-D on Apple Silicon with Lighter

This profile gives Dieter's simulated Luxonis camera access to the Apple GPU. Lighter exposes a Vulkan device, and a patched Mesa Zink build runs MuJoCo's OpenGL renderer on it through EGL. `./dieter.py start` selects this profile by default on Mac. Dieter keeps MuJoCo 4.1.0, its existing camera topics, and the same browser viewer and control stack.

Run from the Dieter repository root. Build or refresh the ordinary Dieter image first, then build the patched rendering base:

```sh
docker compose -f docker/compose.yml build robot
docker build --platform linux/arm64 --target lighter \
  -t dieter-rendering:lighter mac/rendering
docker compose -f docker/compose.yml -f mac/compose.lighter.yml up -d --build
```

If you already have the matching patched `xlerobot:jazzy-lighter` base, you can skip its rebuild. Set `DIETER_LIGHTER_RENDERING_IMAGE=xlerobot:jazzy-lighter` for the last command. The override uses a separate Dieter image tag and passes `lighter.sh/gpu=all` to the robot container. The `dieter.py` launcher applies this overlay automatically. Direct Compose launches need both files on subsequent runs. Add `-f docker/compose.nav.yml` to include navigation.

Verify hardware rendering and numerical depth using the checker carried over from XLeRobotROS:

```sh
docker compose -f docker/compose.yml -f mac/compose.lighter.yml exec robot \
  /opt/dieter-zink-env /opt/dieter/bin/python /opt/dieter-check-rendering \
  --frames 2 --require-accelerated
```

Look for Zink and an Apple GPU in the renderer name. A software renderer or an incorrect depth sample makes the check fail. To return to the CPU camera build, run `docker compose -f docker/compose.yml up -d` using the base file alone.

## Provenance

The [rendering recipe, checker, licenses, and Mesa patches](rendering/) are carried over from [XLeRobotROS at `d845920`](https://github.com/cristidragomir97/XLeRobotROS/tree/d845920d32d218b1c460d3866db78d71fc086a4d/docker/rendering). The only changes to the recipe are two Docker build-context paths. The optional Dieter layer copies the compiled rendering stack and scopes its settings to the camera process.

## Validation

On an M4 with Lighter 0.13.11 and MuJoCo 4.1.0, the checker reported Zink on the Apple M4 Vulkan device and passed RGB, 1.9900 m metric depth, and segmentation. A separate Dieter launch published synchronized RGB, depth, and camera info at the existing 320 × 240 resolution. Its camera process loaded both the patched Mesa and the Virtio Vulkan driver. Mesa reported missing Vulkan capabilities, including depth clip enable, so rendering parity across arbitrary scenes remains unverified.
