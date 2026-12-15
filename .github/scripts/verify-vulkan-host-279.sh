#!/usr/bin/env bash
set -euo pipefail
sudo apt-get -o Dir::Etc::sourcelist=/etc/apt/sources.list.d/ubuntu.sources -o Dir::Etc::sourceparts=- update
sudo apt-get -o Dir::Etc::sourcelist=/etc/apt/sources.list.d/ubuntu.sources -o Dir::Etc::sourceparts=- install -y libvulkan-dev mesa-vulkan-drivers glslang-tools spirv-tools
mkdir -p "$RUNNER_TEMP/playforge-shaders"
glslangValidator -V --target-env vulkan1.0 android/app/src/main/cpp/triangle.vert -o "$RUNNER_TEMP/playforge-shaders/triangle.vert.spv"
glslangValidator -V --target-env vulkan1.0 android/app/src/main/cpp/triangle.frag -o "$RUNNER_TEMP/playforge-shaders/triangle.frag.spv"
spirv-val --target-env vulkan1.0 "$RUNNER_TEMP/playforge-shaders/triangle.vert.spv"
spirv-val --target-env vulkan1.0 "$RUNNER_TEMP/playforge-shaders/triangle.frag.spv"
python3 - <<'PY'
import os, pathlib, struct
root=pathlib.Path(os.environ["RUNNER_TEMP"])/"playforge-shaders"
for stage in ("vert","frag"):
    data=(root/f"triangle.{stage}.spv").read_bytes()
    words=struct.unpack("<"+"I"*(len(data)//4),data)
    assert words[0]==0x07230203
    (root/f"triangle_{stage}.h").write_text("static const uint32_t triangle_"+stage+"[] = {"+",".join(hex(w)+"u" for w in words)+"};\n")
PY
cc -std=c11 -Wall -Wextra -Werror -I"$RUNNER_TEMP/playforge-shaders" android/app/src/main/cpp/vulkan_probe.c -lvulkan -o "$RUNNER_TEMP/vulkan-host-probe"
ICD=$(find /usr/share/vulkan/icd.d -name 'lvp_icd*.json' | head -1)
test -n "$ICD"
VK_ICD_FILENAMES="$ICD" timeout 15s "$RUNNER_TEMP/vulkan-host-probe" | tee "$RUNNER_TEMP/vulkan-host.log"
grep -Fxq PLAYFORGE_ANDROID_VULKAN_OK "$RUNNER_TEMP/vulkan-host.log"
grep -Fxq PLAYFORGE_VULKAN_TRIANGLE_OK "$RUNNER_TEMP/vulkan-host.log"
grep -Fxq PF257_HOST_INVENTORY_COMPLETE "$RUNNER_TEMP/vulkan-host.log"
grep -Fxq PF257_EXTENSION_LIST_COMPLETE=1 "$RUNNER_TEMP/vulkan-host.log"
grep -q "^PF257_BUFFER DMA_BUF " "$RUNNER_TEMP/vulkan-host.log"
