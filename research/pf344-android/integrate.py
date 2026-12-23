"""PF343 manual offline diagnostic, independent of historical PF255/256 and the batch."""
from pathlib import Path
import hashlib, re, sys, zipfile

ROOT = Path('android/app/src/main')
K = ROOT/'kotlin/com/playforge/playforge'
UI = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ASSET = ROOT/'assets/pf343/guest.bin'
PIN = '57ad3e56204ad327228c1290c4387788b0b38c31d3bb1635abbd19c9c7c2e737'
ZIP = '41a9ad78083687cd5cb7ccd83726f5584628a6b71e4089b52e323486ebc302d2'
REF = '1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634'
def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError((a,s.count(a)))
    return s.replace(a,b)

def activity(s):
    anchor='                if (call.method == "testWineVirgl256") {'
    start=s.index(anchor)
    end=s.index('                    return@setMethodCallHandler\n                }',start)
    block=s[start:end].replace('testWineVirgl256','testWineVirgl343').replace('WineVirgl256.run','WineVirgl343.run').replace('ANDROID_256_WINE_D3D11_VIRGL','ANDROID_344_WINE_FL93')
    assert block.count('WineVirgl343.run(')==1 and 'raw170Source()' in block
    assert 'linuxBootForeground' in block and 'wineCandidateBusy.compareAndSet' in block
    assert 'SECURITY_REVIEW' in s and 'testWineVirgl343' not in s
    # A fresh foreground confirmation is required even for a direct channel call.
    head,body=block.split('\n',1)
    dialog=head+'''
                    if (call.arguments != null || !linuxBootForeground || isFinishing || isDestroyed) {
                        result.error("CANDIDATE_BUSY","Foreground required. No arguments accepted.",null)
                        return@setMethodCallHandler
                    }
                    val ar343 = java.util.Locale.getDefault().language == "ar"
                    fun decline343() {
                        result.success(mapOf("status" to "blocked", "message" to "PF344_CANCELLED"))
                    }
                    android.app.AlertDialog.Builder(this@MainActivity)
                        .setTitle("PF344 · Wine VirGL FL9.3")
                        .setMessage(if (ar343) "تشغيل اختبار رسم ثابت دون شبكة على نسخة مؤقتة من القرص؟ يتطلب 6 GiB ذاكرة و10 GiB مساحة متاحة. أبق التطبيق في الواجهة." else "Run a fixed offline draw on a disposable disk copy? Keep the app foregrounded. Requires 6 GiB free RAM and 10 GiB free storage.")
                        .setNegativeButton(if (ar343) "إلغاء" else "Cancel") { _, _ -> decline343() }
                        .setOnCancelListener { decline343() }
                        .setPositiveButton(if (ar343) "تشغيل الاختبار" else "Run test") { _, _ ->
'''+body+'''                        }.show()
                    return@setMethodCallHandler
                }
'''
    s=one(s,'val permitted = setOf(', 'val permitted = setOf("testWineVirgl343", ')
    return one(s,anchor,dialog+anchor)

def ui(s):
    anchor='_unified340Panel(),'
    assert 'testWineVirgl343' not in s
    return one(s,anchor,'''Card(
            child: ListTile(
              leading: const Icon(Icons.memory),
              title: Text(t('اختبار الرسم PF344 · Wine VirGL 9.3', 'PF344 · Wine VirGL 9.3 draw test')),
              subtitle: Text(t('اختبار يدوي دون شبكة · يتطلب قرص Wine الأصلي', 'Manual offline test · requires original Wine disk')),
              onTap: _busy ? null : () => _x11('testWineVirgl343'),
            ),
          ),
          '''+anchor)

def runner(s):
    assert 'PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits' in s
    assert '"-nic","none"' in s and 'sha(source)==sourceDigest' in s
    assert 'libplayforge_qemu_virgl256.so' in s and 'libvirglrende256.so' in s
    assert REF in s
    s=one(s,'internal object WineVirgl256','internal object WineVirgl343')
    s=one(s,'winevirgl256-','winevirgl343-')
    s=one(s,'"initramfs.gz" to "39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e"', '"initramfs.gz" to "'+PIN+'"')
    s=one(s,'assets.open("diagnostic/winevirgl255/$assetName")','assets.open(if (name=="initramfs.gz") "pf343/guest.bin" else "diagnostic/winevirgl255/$assetName")')
    s=s.replace('PLAYFORGE_ANDROID_256_WINE_D3D11_VIRGL','PLAYFORGE_ANDROID_344_WINE_FL93').replace('FL10_1 SM4_1','FL9_3 FXC')
    s=s.replace('PF254_WINE_RGBA_', 'PF342_RGBA_').replace('PF254_WINE_GUEST_COMPLETE','PF342_GUEST_COMPLETE').replace('PF250C_WINE_VIRGL_DRAW_OK','PF342_WINE_VIRGL_DRAW_OK')
    s=one(s,'PF249_D3D11_TRIANGLE_OK green_pixels=$greenCount','PF342_FL93_FXC_READBACK_OK')
    markers=['PF342_FL93_START','PF341_DEVICE requested=9300 returned=9300 HRESULT=0x00000000','PF341_CLEAR_READBACK bytes=16384','PF341_SHADER_MODELS vs_4_0_level_9_3 ps_4_0_level_9_3','PF341_DRAW_COMPILER FXC','PF341_READBACK bytes=16384','PF342_WINE_EXIT=0','PF342_FL93_FXC_READBACK_OK']
    s=one(s,'PF255B_FEATURE_10_1_CONFIRMED','","'.join(markers))
    a=s.index('                ordered && lines.count { it.startsWith("PF255_FEATURE_REQUEST=")')
    b=s.index('unchanged && lines.any',a)
    s=s[:a]+'''                ordered && listOf("PF341_DEVICE ","PF341_DRAW_COMPILER ","PF342_WINE_EXIT=").all { prefix -> lines.count { it.startsWith(prefix) }==1 } &&
                lines.none { it.startsWith("PF344_STAGE_FAILED") || it.startsWith("PF344_DRAW_FAILED") || it.startsWith("PF341_STAGE_FAILED") || it.contains("swrast",true) && it.contains("GL_RENDERER:") } &&
                lines.indexOf("PF342_FL93_START") < lines.indexOfFirst { it.contains("trace:d3d:") && it.contains("GL_RENDERER:") } &&
                lines.indexOfLast { it.contains("trace:d3d:") && it.contains("GL_RENDERER:") } < lines.indexOf("PF342_WINE_EXIT=0") &&
                '''+s[b:]
    s=one(s,'include(6) { it.startsWith("PF255_FEATURE_REQUEST=") }','include(16) { it.startsWith("PF341_") || it.startsWith("PF342_") }\n                include(24) { it.startsWith("PF344_") }')
    s=one(s,'include(3) { it.startsWith("PF249_D3D11_ADAPTER ") || it.startsWith("PF255B_") }','include(4) { it.contains("GPU maximum feature level") || it.contains("GL_VERSION:") }')
    assert 'feature=a100' not in s and 'PF255B_' not in s and 'PF342_RGBA_BEGIN' in s
    return s

def verify_apk(apk):
    with zipfile.ZipFile(apk) as z:
        assert [n for n in z.namelist() if n.startswith('assets/pf343/')] == ['assets/pf343/guest.bin']
        assert hashlib.sha256(z.read('assets/pf343/guest.bin')).hexdigest()==PIN
        assert hashlib.sha256(z.read('assets/diagnostic/winevirgl255/reference-d3d11-rgba.bin')).hexdigest()==REF
    assert (K/'WineVirgl343.kt').read_text()==runner((K/'WineVirgl256.kt').read_text())

def integrate(archive):
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==ZIP
    with zipfile.ZipFile(archive) as z:
        boot=z.read('initramfs.bin')
        assert hashlib.sha256(boot).hexdigest()==PIN and len(boot)==17226728
        assert hashlib.sha256(z.read('reference.rgba')).hexdigest()==REF
    assert not ASSET.exists() and not (K/'WineVirgl343.kt').exists()
    ASSET.parent.mkdir(parents=True)
    ASSET.write_bytes(boot)
    (K/'WineVirgl343.kt').write_text(runner((K/'WineVirgl256.kt').read_text()))
    for path,fn in [(K/'MainActivity.kt',activity),(UI,ui)]:
        path.write_text(fn(path.read_text()))
    print('PF344_FIXED_MANUAL_PROBE_INTEGRATED')

if __name__=='__main__':
    if not __debug__: raise RuntimeError("assertions required")
    if sys.argv[1]=='verify':
        verify_apk(Path(sys.argv[2]))
    else:
        integrate(Path(sys.argv[1]))
