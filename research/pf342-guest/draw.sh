# The software baseline has finished. This stage uses only the VirGL display.
for f in pf342.exe triangle.hlsl fxc-vs.dxbc fxc-ps.dxbc; do
  install -o 1000 -g 1000 -m 644 "/pf-7zip/$f" "/home/pfprobe/pf250c/$f"
done
(
  cd /home/pfprobe/pf250c
  echo PF342_FL93_START
  rc=0
  run_wine /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl WINEDEBUG=-all,+d3d,+d3d11 /github/home/wine-wow64/bin/wine /home/pfprobe/pf250c/pf342.exe 9300 > draw.log 2>&1 || rc=$?
  tr -d '\r' < draw.log > clean.log
  grep -Ei 'GL_RENDERER:|GL_VERSION:|GPU maximum feature level|^PF341_|Failed to create command stream|Failed to create wined3d|:err:d3d' clean.log | tail -n 100 || true
  echo "PF342_WINE_EXIT=$rc"
  test "$rc" = 0
  grep -Eiq 'trace:d3d:.*GL_RENDERER:.*virgl.*Adreno' clean.log
  if grep -Eiq 'GL_RENDERER:.*(llvmpipe|softpipe|swrast)' clean.log; then exit 1; fi
  for marker in 'PF341_DEVICE requested=9300 returned=9300 HRESULT=0x00000000' 'PF341_CLEAR_READBACK bytes=16384' 'PF341_SHADER_MODELS vs_4_0_level_9_3 ps_4_0_level_9_3' 'PF341_DRAW_COMPILER FXC' 'PF341_READBACK bytes=16384'; do
    test "$(grep -Fxc "$marker" clean.log)" = 1
  done
  for f in pf342.exe triangle.hlsl fxc-vs.dxbc fxc-ps.dxbc; do
    cmp "/pf-7zip/$f" "$f"
  done
  test "$(stat -c %s rgba.bin)" = 16384
  test "$(stat -c %s clear.bin)" = 16384
  echo 'c34fb4331b2d031d7c644860b54a678424c66ef12352fc165a91dc09840d98fd  clear.bin' | sha256sum -c -
  echo '1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634  rgba.bin' | sha256sum -c -
  echo PF342_FL93_FXC_READBACK_OK
)
run_wine /usr/bin/env DISPLAY=:98 /github/home/wine-wow64/bin/wineserver -w
kill "$xorgpid"
wait "$xorgpid" || true
echo PF342_WINE_VIRGL_DRAW_OK
echo PF342_RGBA_BEGIN
base64 -w 76 /home/pfprobe/pf250c/rgba.bin
echo PF342_RGBA_END
echo PF342_GUEST_COMPLETE
