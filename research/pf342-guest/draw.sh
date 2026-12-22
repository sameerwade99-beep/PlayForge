
# PF344: strict VirGL draw diagnostics.
for f in pf342.exe triangle.hlsl fxc-vs.dxbc fxc-ps.dxbc; do
  install -o 1000 -g 1000 -m 644 "/pf-7zip/$f" "/home/pfprobe/pf250c/$f" || exit 1
done

(
  cd /home/pfprobe/pf250c || exit 1

  fail344() {
    echo "PF344_STAGE_FAILED $1"
    exit 1
  }

  rm -f rgba.bin clear.bin draw.log clean.log || fail344 CLEANUP

  echo PF342_FL93_START
  echo PF344_DIAGNOSTICS_START

  rc=0
  run_wine /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl WINEDEBUG=-all,+d3d,+d3d11 /github/home/wine-wow64/bin/wine /home/pfprobe/pf250c/pf342.exe 9300 > draw.log 2>&1 || rc=$?

  tr -d '\r' < draw.log > clean.log || fail344 LOG

  grep -Ei 'GL_RENDERER:|GL_VERSION:|GPU maximum feature level|^PF341_|Failed to create command stream|Failed to create wined3d|:err:d3d' clean.log | tail -n 100 || true

  echo "PF342_WINE_EXIT=$rc"

  test "$rc" = 0 || fail344 WINE_EXIT
  echo PF344_WINE_EXIT_OK

  grep -Eiq 'trace:d3d:.*GL_RENDERER:.*virgl.*Adreno' clean.log || fail344 VIRGL_RENDERER

  if grep -Eiq 'GL_RENDERER:.*(llvmpipe|softpipe|swrast)' clean.log; then
    fail344 SOFTWARE_RENDERER
  fi

  echo PF344_RENDERER_OK

  for marker in \
    'PF341_DEVICE requested=9300 returned=9300 HRESULT=0x00000000' \
    'PF341_CLEAR_READBACK bytes=16384' \
    'PF341_SHADER_MODELS vs_4_0_level_9_3 ps_4_0_level_9_3' \
    'PF341_DRAW_COMPILER FXC' \
    'PF341_READBACK bytes=16384'; do

    count=$(grep -Fxc "$marker" clean.log || true)
    echo "PF344_MARKER_COUNT=$count marker=$marker"
    test "$count" = 1 || fail344 REQUIRED_MARKER
  done

  echo PF344_MARKERS_OK

  for f in pf342.exe triangle.hlsl fxc-vs.dxbc fxc-ps.dxbc; do
    cmp "/pf-7zip/$f" "$f" || fail344 "ASSET_$f"
  done

  echo PF344_ASSETS_OK

  for f in clear.bin rgba.bin; do
    test -f "$f" || fail344 "MISSING_$f"
    bytes=$(stat -c %s "$f") || fail344 "STAT_$f"
    echo "PF344_FILE=$f bytes=$bytes"
    sha256sum "$f" || fail344 "HASH_$f"
    test "$bytes" = 16384 || fail344 "SIZE_$f"
  done

  clear_ok=0
  rgba_ok=0

  echo 'c34fb4331b2d031d7c644860b54a678424c66ef12352fc165a91dc09840d98fd  clear.bin' | sha256sum -c - && clear_ok=1

  echo '1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634  rgba.bin' | sha256sum -c - && rgba_ok=1

  echo "PF344_HASH_STATUS clear=$clear_ok rgba=$rgba_ok"

  if test "$clear_ok" != 1 || test "$rgba_ok" != 1; then
    echo PF344_DIAGNOSTIC_RGBA_BEGIN
    base64 -w 76 rgba.bin || fail344 BASE64
    echo PF344_DIAGNOSTIC_RGBA_END
    fail344 PIXEL_HASH_MISMATCH
  fi

  echo PF344_PIXEL_HASH_OK
  echo PF342_FL93_FXC_READBACK_OK

) || {
  echo PF344_DRAW_FAILED
  exit 1
}

run_wine /usr/bin/env DISPLAY=:98 /github/home/wine-wow64/bin/wineserver -w || exit 1

kill "$xorgpid" || exit 1
wait "$xorgpid" || true

echo PF342_WINE_VIRGL_DRAW_OK
echo PF342_RGBA_BEGIN
base64 -w 76 /home/pfprobe/pf250c/rgba.bin || exit 1
echo PF342_RGBA_END
echo PF342_GUEST_COMPLETE
echo PF344_DIAGNOSTICS_COMPLETE
