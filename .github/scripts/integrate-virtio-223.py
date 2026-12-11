from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
a=s.index("    private val game222Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b].replace("game222","game223").replace("Game222","Game223").replace("Game 222","Game 223").replace("GAME_222","GAME_223").replace("gui222-extended-session-bootstrap","gui223-virtio-gzip3-bootstrap").replace("23738527L","23739136L").replace("fb4bde5faaa81a86759c2b25223bc000665072a5735453a199388b7a7e452290","c350939953abbe980b5661a0f3019e826592bd221a9d9664255076d98ccbbd20")
assert "game223Source()" in clone and "23739136L" in clone and "gui223-virtio-gzip3-bootstrap.cpio.gz" in clone
s=s[:b]+clone+s[b:]
edit("private val game222Request = 7235","private val game222Request = 7235\n    private val game223Request = 7236")
edit("&& requestCode != game222Request) return","&& requestCode != game222Request && requestCode != game223Request) return")
edit("game222Request -> importGame222(uri)","game222Request -> importGame222(uri)\n                    game223Request -> importGame223(uri)")
edit('"importGame222", "testWineGame222", "ackGame199"','"importGame222", "testWineGame222", "importGame223", "testWineGame223", "ackGame199"')
edit('if (call.method == "importGame222" ||','if (call.method == "importGame223" || call.method == "importGame222" ||')
edit('"importGame222" -> game222Request','"importGame222" -> game222Request\n                            "importGame223" -> game223Request')
edit('|| call.method == "testWineGame222") {','|| call.method == "testWineGame222" || call.method == "testWineGame223") {')
edit('val extended222 = call.method == "testWineGame222"','val virtio223 = call.method == "testWineGame223"\n                    val extended222 = call.method == "testWineGame222" || virtio223')
edit('.setMessage(if (extended222)', '.setMessage(if (virtio223) "Experimental offline VirtIO HD diagnostic: one authorized startup click, 1–24 manual movements, explicit Finish and at least 90 seconds of interactive delivery. No automatic fallback. / جلسة VirtIO تجريبية بدقة HD حتى 24 حركة وإيقاف صريح وعرض 90 ثانية على الأقل." else if (extended222)')
edit('gameInteractive217, game221, extended222) else null','gameInteractive217, game221, extended222, virtio223) else null')
edit('val game221: Boolean = false, val extended222: Boolean = false) {','val game221: Boolean = false, val extended222: Boolean = false, val virtio223: Boolean = false) {')
edit('val extended222 = live?.extended222 == true','val extended222 = live?.extended222 == true\n              val virtio223 = live?.virtio223 == true\n              check(!virtio223 || (extended222 && game221))')
edit('val gameSource = if (extended222)','val gameSource = if (virtio223) game223Source().also { verifyGame223Source(it) } else if (extended222)')
edit('val gameBytes = if (extended222)','val gameBytes = if (virtio223) game223Bytes else if (extended222)')
edit('val gameSha = if (extended222)','val gameSha = if (virtio223) game223Sha else if (extended222)')
edit('*(if (gameBinary210 || game221) arrayOf("-serial", "unix:binary210.sock,server=on,wait=off")','*(if (virtio223) arrayOf("-chardev", "socket,id=pfhd,path=binary210.sock,server=on,wait=off", "-device", "virtio-serial-pci", "-device", "virtserialport,chardev=pfhd,name=org.playforge.hd223") else if (gameBinary210 || game221) arrayOf("-serial", "unix:binary210.sock,server=on,wait=off")')
edit('val nativeVerified221 = game221 && live?.native221?.verifyReport(exit,complete,report) == true','''val virtioVerified223 = !virtio223 || GameVirtioProof223.verify(report)
    val nativeVerified221 = game221 && live?.native221?.verifyReport(exit,complete,report) == true && virtioVerified223''')
edit('if (extended222) "extended222" else "short221"','if (virtio223) "virtio223" else if (extended222) "extended222" else "short221"')
edit('if (extended222) "PLAYFORGE_ANDROID_GAME_222_EXTENDED_TRANSPORT_OK" else "PLAYFORGE_ANDROID_GAME_221_NATIVE_TRANSPORT_OK"','if (virtio223) "PLAYFORGE_ANDROID_GAME_223_VIRTIO_TRANSPORT_OK" else if (extended222) "PLAYFORGE_ANDROID_GAME_222_EXTENDED_TRANSPORT_OK" else "PLAYFORGE_ANDROID_GAME_221_NATIVE_TRANSPORT_OK"')
p.write_text(s)
(root/"GameVirtioProof223.kt").write_text('''package com.playforge.playforge

internal object GameVirtioProof223 {
    fun verify(report: String): Boolean {
        val lines=report.lines()
        val markers=listOf("PF223_VIRTIO_HD_PORT_OK","PF223_VIRTIO_HD_OPEN_OK","PF223_PROFILE_COMPLETE","PF223_FUSED_RGB_COMPLETE")
        return markers.all { m -> lines.count { it==m }==1 } &&
            markers.map { lines.indexOf(it) }.zipWithNext().all { (a,b) -> a<b } &&
            lines.none { it.startsWith("PF223_VIRTIO_HD_UNAVAILABLE") }
    }
}
''')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
lines=d.splitlines(keepends=True)
hits=0
for i,line in enumerate(lines):
    if ("final isWine11Live =" in line or "final wineFrameCount =" in line or
        "'cancelWineGui180Live' : 'cancelFixedVmLiveBoot'" in line or
        ("if (_x11Operation == 'testFixedVmLiveBoot'" in line and "Card(child:" in line) or
        "Text('FRAME ${_liveFrameIndex" in line):
        for var in ("operation","_x11Operation"):
            old=f"{var} == 'testWineGame222'"
            if old in line:
                hits+=line.count(old)
                line=line.replace(old,old+f" || {var} == 'testWineGame223'")
        lines[i]=line
assert hits>=1
d="".join(lines)
anchor="                      if (operation == 'testWineGame222') {"
assert d.count(anchor)==1
d=d.replace(anchor,"""                      if (operation == 'testWineGame223') {
                        final virtioOk = ok && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_223_VIRTIO_TRANSPORT_OK');
                        result['message'] = "${result['message']}\\n${virtioOk ? 'PLAYFORGE_ANDROID_GAME_223_VIRTIO_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_223_VIRTIO_LIVE_INCOMPLETE'}";
                      }
"""+anchor)
anchor="onTap: _busy ? null : () => _x11('testWineGame222'),\n          )),"
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف VirtIO المحسن 223', 'Import optimized VirtIO 223 bootstrap')),
            subtitle: const Text('gui223-virtio-gzip3-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame223'),
          )),
          Card(child: ListTile(
            title: Text(t('جلسة اللعب المحسنة VirtIO HD 223', 'Optimized VirtIO HD game session 223')),
            subtitle: Text(t('اختبار تجريبي حتى 24 حركة وعرض 90 ثانية على الأقل.', 'Experimental: up to 24 movements and at least 90 seconds of interactive delivery.')),
            onTap: _busy ? null : () => _x11('testWineGame223'),
          )),""")
ui.write_text(d)
assert all(x in s for x in ('verifyGame221Source(it)','verifyGame222Source(it)','verifyGame223Source(it)','"-nic", "none"','runNative221(child,dir)','unix:binary210.sock,server=on,wait=off','virtserialport,chardev=pfhd,name=org.playforge.hd223','sourceUnchanged','env.clear()','thermalOkay()'))
assert s.count("virtserialport,chardev=pfhd,name=org.playforge.hd223")==1
print("PLAYFORGE_223_VIRTIO_SOURCE_INTEGRATION_OK")
