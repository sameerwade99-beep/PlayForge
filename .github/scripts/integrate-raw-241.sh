set -euo pipefail
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(path,a,b):
    s=path.read_text()
    assert s.count(a)==1,(str(path),a,s.count(a))
    path.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game223Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b]
for old,new in [("game223","game234"),("Game223","Game234"),("GAME_223","GAME_234"),("Game 223","Game 234"),("gui228-guest-profile-bootstrap","gui241-fused-raw-bootstrap"),("23739164L","23798505L"),("a9eb1926488cb46d39da55b9a9de60eed0f7bd1bb70dc2a64f093f90b466b4ab","91681368d30da6f081da12c9e4c13e1f65ec928038229cc3abbbfb26cbcea3e1")]:
    assert old in clone,old
    clone=clone.replace(old,new)
p.write_text(s[:b]+clone+s[b:])
edit(p,"private val game223Request = 7236","private val game223Request = 7236\n    private val game234Request = 7237")
edit(p,"&& requestCode != game223Request) return","&& requestCode != game223Request && requestCode != game234Request) return")
edit(p,"game223Request -> importGame223(uri)","game223Request -> importGame223(uri)\n                    game234Request -> importGame234(uri)")
edit(p,'"importGame223", "testWineGame223", "ackGame199"','"importGame223", "testWineGame223", "importGame234", "ackGame199"')
edit(p,'if (call.method == "importGame223" ||','if (call.method == "importGame234" || call.method == "importGame223" ||')
edit(p,'"importGame223" -> game223Request','"importGame223" -> game223Request\n                            "importGame234" -> game234Request')
edit(p,'val optIn227 = if (virtio223) android.widget.RadioGroup(this).apply {','''val rawOpt234 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Raw XWD / GZIP comparison 234 — اختبار النقل الخام (requires 234 bootstrap)"
              isChecked = false
          } else null
          val optIn227 = if (virtio223) android.widget.RadioGroup(this).apply {''')
edit(p,'.apply { optIn227?.let { setView(it) } }','''.apply { optIn227?.let { radio ->
                          setView(android.widget.LinearLayout(this@MainActivity).apply {
                              orientation = android.widget.LinearLayout.VERTICAL
                              addView(radio)
                              addView(checkNotNull(rawOpt234))
                          })
                      } }''')
edit(p,'if (virtio223) (optIn227?.checkedRadioButtonId ?: 1) else 1) else null','if (virtio223) (optIn227?.checkedRadioButtonId ?: 1) else 1, rawOpt234?.isChecked == true) else null')
edit(p,'val requested227: Int = 1) {','val requested227: Int = 1, val raw234: Boolean = false) {')
edit(p,'GameLimits221.EXTENDED else GameLimits221.SHORT) {','GameLimits221.EXTENDED else GameLimits221.SHORT, raw234) {')
edit(p,'check(!virtio223 || (extended222 && game221))','check(!virtio223 || (extended222 && game221))\n              val raw234 = live?.raw234 == true\n              check(!raw234 || virtio223)')
edit(p,'val gameSource = if (virtio223)','val gameSource = if (raw234) game234Source().also { verifyGame234Source(it) } else if (virtio223)')
edit(p,'val gameBytes = if (virtio223)','val gameBytes = if (raw234) game234Bytes else if (virtio223)')
edit(p,'val gameSha = if (virtio223)','val gameSha = if (raw234) game234Sha else if (virtio223)')
edit(p,'GameGuest228.parse(report,(live?.native221?.acceptedFrames() ?: 0)-20)','GameGuest228.parse(report,(live?.native221?.acceptedFrames() ?: 0)-20,live?.raw234 == true)')
edit(p,'if (virtio223) phases.add(guest228 ?: "PF228_GUEST_PROFILE_INVALID_OR_INCOMPLETE")','if (virtio223) phases.add(guest228 ?: "PF228_GUEST_PROFILE_INVALID_OR_INCOMPLETE")\n    if (virtio223) phases.add("PF241_FUSED_RAW_COMPARISON=" + (live?.raw234 == true))')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
anchor="onTap: _busy ? null : () => _x11('importGame223'),\n          )),"
edit(ui,anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف الالتقاط الموحد 241', 'Import fused RAW 241 bootstrap')),
            subtitle: const Text('gui241-fused-raw-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame234'),
          )),""")
p=root/"GameFrameWire221.kt"
edit(p,"val remainingWireNs: Long = 0)","val remainingWireNs: Long = 0, val rawDigest: ByteArray? = null)")
edit(p,"limits: GameLimits221 = GameLimits221.SHORT): Frame {","limits: GameLimits221 = GameLimits221.SHORT, mixed: Boolean = false): Frame {")
edit(p,"val data = DataInputStream(input)","val data = DataInputStream(input)\n        if(mixed && expectedIndex>=22) return GameRaw234.read(data,expectedIndex,wireStart)")
p=root/"GameTransport221.kt"
edit(p,"private val limits: GameLimits221 = GameLimits221.SHORT\n","private val limits: GameLimits221 = GameLimits221.SHORT,\n    private val mixed: Boolean = false\n")
edit(p,"GameFrameWire221.read(input, expected, limits)","GameFrameWire221.read(input, expected, limits, mixed)")
edit(p,"frameOut.write(reply.bytes())","frameOut.write(if(frame.rawDigest==null) reply.bytes() else GameRaw234.ack(index,reply.stop,frame.rawDigest))")
p=root/"GameLocalSockets221.kt"
edit(p,"private val limits: GameLimits221\n","private val limits: GameLimits221,\n    private val mixed: Boolean\n")
edit(p,"{ abort() }, limits)","{ abort() }, limits, mixed)")
edit(p,"limits: GameLimits221 = GameLimits221.SHORT): GameLocalSockets221","limits: GameLimits221 = GameLimits221.SHORT, mixed: Boolean = false): GameLocalSockets221")
edit(p,"GameLocalSockets221(child,control,frames,foreground,limits)","GameLocalSockets221(child,control,frames,foreground,limits,mixed)")
p=root/"GameNativeSession221.kt"
edit(p,"private val limits: GameLimits221 = GameLimits221.SHORT,","private val limits: GameLimits221 = GameLimits221.SHORT,\n    private val mixed: Boolean = false,")
edit(p,"GameLocalSockets221.connect(process,workspace,::active,limits)","GameLocalSockets221.connect(process,workspace,::active,limits,mixed)")
edit(p,'fun perf225Summary(): String = perf225.summary() + "\\n" + perf226.summary()','private val perf234 = GamePerf234()\n    fun perf225Summary(): String = if(mixed) perf234.summary() else perf225.summary() + "\\n" + perf226.summary()')
edit(p,"perf225.add(stages,f.compressedBytes)\n                            perf226.add(i,f.firstByteNs,f.remainingWireNs,stages,f.compressedBytes)","if(mixed) perf234.add(i,f.rawDigest!=null,f.compressedBytes,stages.sum()) else {\n                                perf225.add(stages,f.compressedBytes)\n                                perf226.add(i,f.firstByteNs,f.remainingWireNs,stages,f.compressedBytes)\n                            }")
p=root/"GameGuest228.kt"
edit(p,"fun parse(report:String, expected:Int):String?","fun parse(report:String, expected:Int, mixed:Boolean=false):String?")
edit(p,"var fallback=0","var fallback=0\n        val groups=Array(2){mutableListOf<Long>()}\n        val storage=Array(2){mutableListOf<Long>()}\n        val snapshot=Array(2){mutableListOf<Long>()}")
edit(p,'require(row[1].toInt()==20+i && row[2]=="3" && row[3] in listOf("3","6"))\n            if(row[3]=="6") fallback++\n            require(row[4].toInt() in 20..262144)', '''require(row[1].toInt()==20+i)
            val raw=mixed && i>=2
            if(raw) {
                require(row[2]=="0" && row[3]=="0" && row[4].toInt() in 100..4194304)
            } else {
                require(row[2]=="3" && row[3] in listOf("3","6"))
                if(row[3]=="6") fallback++
                require(row[4].toInt() in 20..262144)
            }''')
edit(p,"previousEnd=t.last()","if(raw) require(t[2]==t[3] && t[3]==t[4])\n            if(mixed) groups[if(raw) 1 else 0].add((t.last()-t.first())*10)\n            if(raw) { storage[i%2].add((t.last()-t.first())*10); snapshot[i%2].add((t[2]-t[0])*10) }\n            previousEnd=t.last()")
edit(p,'val names=listOf("snapshot","fused_rgb","gzip","sha256","send_ack")','''if(mixed) {
            require(groups.all { it.isNotEmpty() })
            fun stats(v:List<Long>):String {
                val s=v.sorted()
                return "frames="+s.size+" median_ms="+(s[(s.size-1)/2]+s[s.size/2])/2+" mean_ms="+s.sum()/s.size
            }
            return@runCatching "PF241_GUEST_GZIP_INIT "+stats(groups[0])+" fallback="+fallback+"\\nPF241_GUEST_RAW "+stats(groups[1])+"\\nPF241_GUEST_FUSED "+stats(storage[0])+" pre_send_"+stats(snapshot[0])+"\\nPF241_GUEST_BASELINE "+stats(storage[1])+" pre_send_"+stats(snapshot[1])
        }
        val names=listOf("snapshot","fused_rgb","gzip","sha256","send_ack")''')
(root/"GameRaw234.kt").write_text('''package com.playforge.playforge

import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest

/** Fixed raw XWD diagnostic; no dynamic dimensions, unbounded allocation, or file I/O. */
internal object GameRaw234 {
    private const val CAP=4194304
    private const val PIXELS=1280*720
    fun read(data:DataInputStream,index:Int,start:Long):GameFrameWire221.Frame {
        require(index in 22..159)
        val first=data.readByte()
        val firstEnd=System.nanoTime()
        val head=ByteArray(12)
        head[0]=first
        data.readFully(head,1,11)
        val h=ByteBuffer.wrap(head).order(ByteOrder.BIG_ENDIAN)
        require(h.int==0x50465852 && h.int==index)
        val length=h.int
        require(length in (100+PIXELS*4)..CAP)
        val xwd=ByteArray(length)
        data.readFully(xwd)
        val wireEnd=System.nanoTime()
        val x=ByteBuffer.wrap(xwd).order(ByteOrder.BIG_ENDIAN)
        val v=IntArray(25){x.int}
        require(v[0] in 100..4096 && v[1]==7 && v[2]==2 && v[3]==24 && v[4]==1280 && v[5]==720 && v[6]==0)
        require(v[7] in 0..1 && v[11]==32 && v[12]==5120 && v[14]==0xff0000 && v[15]==0xff00 && v[16]==0xff && v[19] in 0..256)
        val offset=v[0]+12*v[19]
        require(length-offset==PIXELS*4)
        val rgb=ByteArray(PIXELS*3)
        val red=if(v[7]==0) 2 else 1
        val blue=if(v[7]==0) 0 else 3
        val green=if(v[7]==0) 1 else 2
        val colors=HashSet<Int>(32)
        for(i in 0 until PIXELS) {
            val p=offset+i*4
            val o=i*3
            rgb[o]=xwd[p+red]; rgb[o+1]=xwd[p+green]; rgb[o+2]=xwd[p+blue]
            if(colors.size<32) colors.add(((rgb[o].toInt() and 255) shl 16) or ((rgb[o+1].toInt() and 255) shl 8) or (rgb[o+2].toInt() and 255))
        }
        require(colors.size>=32)
        val converted=System.nanoTime()
        val digest=MessageDigest.getInstance("SHA-256").digest(rgb)
        val verified=System.nanoTime()
        return GameFrameWire221.Frame(index,rgb,wireEnd-start,converted-wireEnd,verified-converted,length,firstEnd-start,wireEnd-firstEnd,digest)
    }
    fun ack(index:Int,stop:Boolean,digest:ByteArray):ByteArray {
        require(index in 22..159 && digest.size==32 && (!stop || index>=31))
        return ByteBuffer.allocate(40).order(ByteOrder.BIG_ENDIAN)
            .put((if(stop) "PRST" else "PRAK").toByteArray(Charsets.US_ASCII)).putInt(index).put(digest).array()
    }
}

internal class GamePerf234 {
    private val times=Array(2){mutableListOf<Long>()}
    private val bytes=LongArray(2)
    private var next=20
    @Synchronized fun add(index:Int,raw:Boolean,payload:Int,ns:Long) {
        require(index==next && index in 20..159 && raw==(index>=22))
        require(payload in if(raw) 100..4194304 else 20..262144)
        require(ns in 0..900000000000L)
        if(index>=20) {
            val i=if(raw) 1 else 0
            times[i].add(ns)
            bytes[i]+=payload
        }
        next++
    }
    @Synchronized fun summary():String = times.indices.joinToString("\\n") { i ->
        val s=times[i].sorted()
        "PF241_HOST_"+(if(i==0) "GZIP" else "RAW")+" frames="+s.size+
            " payload_bytes="+bytes[i]+" median_us="+(if(s.isEmpty()) 0 else (s[(s.size-1)/2]+s[s.size/2])/2000)
    }
}
''')
PY
git diff --check
cat > "$RUNNER_TEMP/Raw234Test.kt" <<'KT'
package com.playforge.playforge
import java.io.ByteArrayInputStream
import java.nio.ByteBuffer
import java.security.MessageDigest
fun main() {
    val n=1280*720
    val expected=ByteArray(n*3){(it%251).toByte()}
    fun packet(order:Int):ByteArray {
        val h=IntArray(25)
        h[0]=100;h[1]=7;h[2]=2;h[3]=24;h[4]=1280;h[5]=720;h[7]=order
        h[11]=32;h[12]=5120;h[14]=0xff0000;h[15]=0xff00;h[16]=0xff
        val b=ByteBuffer.allocate(12+100+n*4)
        b.putInt(0x50465852).putInt(22).putInt(100+n*4)
        h.forEach{b.putInt(it)}
        for(i in 0 until n) {
            val r=expected[i*3];val g=expected[i*3+1];val blue=expected[i*3+2]
            if(order==0) b.put(blue).put(g).put(r).put(0.toByte()) else b.put(0.toByte()).put(r).put(g).put(blue)
        }
        return b.array()
    }
    fun read(bytes:ByteArray,index:Int=22,mixed:Boolean=true)=GameFrameWire221.read(ByteArrayInputStream(bytes),index,GameLimits221.EXTENDED,mixed)
    for(order in 0..1) {
        val f=read(packet(order))
        check(f.rgb.contentEquals(expected))
        check(f.rawDigest!!.contentEquals(MessageDigest.getInstance("SHA-256").digest(expected)))
        val ack=GameRaw234.ack(22,false,f.rawDigest!!)
        check(String(ack.copyOfRange(0,4))=="PRAK" && ByteBuffer.wrap(ack,4,4).int==22)
        check(ack.copyOfRange(8,40).contentEquals(f.rawDigest!!))
        check(String(GameRaw234.ack(32,true,f.rawDigest!!).copyOfRange(0,4))=="PRST")
    }
    val p=packet(0)
    for(b in listOf(p.copyOf(100),p.clone().apply { ByteBuffer.wrap(this).putInt(8,4194305) },p.clone().apply { ByteBuffer.wrap(this).putInt(12+16,1279) },p.clone().apply { ByteBuffer.wrap(this).putInt(4,24) },p.clone().apply { fill(0,112,size) })) {
        check(runCatching { read(b) }.isFailure)
    }
    check(runCatching { read(p,22,false) }.isFailure)
    check(runCatching { read(p,23,true) }.isFailure)
    val odd=p.clone().apply { ByteBuffer.wrap(this).putInt(4,23) }
    check(read(odd,23,true).rgb.contentEquals(expected))
    check(String(GameRaw234.ack(31,true,MessageDigest.getInstance("SHA-256").digest(expected)).copyOfRange(0,4))=="PRST")
    val rows=(20..31).map { i ->
        val s=i*10
        if(i>=22) "PF228_GUEST_PROFILE $i 0 0 3686500 $s.00 $s.10 $s.10 $s.10 $s.10 $s.90"
        else "PF228_GUEST_PROFILE $i 3 3 99000 $s.00 $s.10 $s.30 $s.60 $s.70 $s.90"
    }
    val all=(listOf("PF214_INTERACTIVE_STREAM_COMPLETE","PF228_GUEST_PROFILE_BEGIN count=12")+rows+listOf("PF228_GUEST_PROFILE_END","PF223_PROFILE_COMPLETE")).joinToString("\n")
    check(GameGuest228.parse(all,12,true)?.contains("PF241_GUEST_RAW frames=10")==true)
    check(GameGuest228.parse(all,12,true)?.contains("PF241_GUEST_FUSED frames=5")==true)
    check(GameGuest228.parse(all,12,true)?.contains("PF241_GUEST_BASELINE frames=5")==true)
    check(GameGuest228.parse(all,12)==null)
    check(GameGuest228.parse(all.replace(" 0 0 3686500 "," 3 3 99000 "),12,true)==null)
    println("PLAYFORGE_234_RAW_READER_AND_PROFILE_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameSessionPolicy221.kt" "$base/GameFrameWire221.kt" "$base/GameRaw234.kt" "$base/GameGuest228.kt" "$RUNNER_TEMP/Raw234Test.kt" -include-runtime -d "$RUNNER_TEMP/raw234.jar"
java -jar "$RUNNER_TEMP/raw234.jar"


python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
edit(p,'if (virtio223 && requested227 == 4) GameLimits221.QUAD_COMPARE else if (extended222) GameLimits221.EXTENDED else GameLimits221.SHORT, raw234','if (virtio223 && (raw234 || requested227 == 4)) GameLimits221.QUAD_COMPARE else if (extended222) GameLimits221.EXTENDED else GameLimits221.SHORT, raw234')
edit(p,'if (tcg227 == GameTcg227.QUAD) 45000 else 90000','if (raw234 || tcg227 == GameTcg227.QUAD) 45000 else 90000')
edit(p,'text = "Raw XWD / GZIP comparison 234 — اختبار النقل الخام (requires 234 bootstrap)"','text = "Fused RAW comparison (45s) — الالتقاط الموحد — 241"\n              setTextColor(android.graphics.Color.WHITE)')
edit(p,'id = count\n                      text = label','id = count\n                      text = label\n                      setTextColor(android.graphics.Color.WHITE)')
edit(p,'orientation = android.widget.LinearLayout.VERTICAL\n                              addView(radio)','orientation = android.widget.LinearLayout.VERTICAL\n                              setBackgroundColor(android.graphics.Color.rgb(24,24,24))\n                              addView(radio)')
edit(p,'explicit Finish, 90 seconds minimum for 1/2 vCPU or 45 seconds for experimental 4 vCPU. No automatic fallback. / جلسة VirtIO تجريبية بدقة HD حتى 24 حركة وإيقاف صريح، 90 ثانية للنواة أو النواتين و45 ثانية للأربع نوى.','explicit Finish, 45 seconds for Raw XWD or 4 vCPU; otherwise 90 seconds. No automatic fallback. / جلسة VirtIO HD حتى 24 حركة وإنهاء صريح؛ 45 ثانية للنقل الخام أو أربع نوى، و90 ثانية في الوضع الآخر.')
edit(p,'private val game234Request = 7237','private val game234Request = 7237\n    private val exe235Request = 7238')
edit(p,'&& requestCode != game234Request) return','&& requestCode != game234Request && requestCode != exe235Request) return')
edit(p,'game234Request -> importGame234(uri)','game234Request -> importGame234(uri)\n                    exe235Request -> inspectExe235(uri)')
edit(p,'"importGame234", "ackGame199"','"importGame234", "inspectGameExe235", "ackGame199"')
edit(p,'if (call.method == "importGame234" ||','if (call.method == "inspectGameExe235" || call.method == "importGame234" ||')
edit(p,'"importGame234" -> game234Request','"importGame234" -> game234Request\n                            "inspectGameExe235" -> exe235Request')
edit(p,'    override fun onActivityResult(requestCode: Int, resultCode: Int, data: android.content.Intent?) {','''    private fun inspectExe235(uri: android.net.Uri): Map<String, Any> {
        check(uri.scheme == "content") { "Only document-provider files accepted" }
        val stream = checkNotNull(contentResolver.openInputStream(uri))
        val detail = stream.use { GameExe235.inspect(it) }
        return mapOf("status" to "verified", "message" to detail)
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: android.content.Intent?) {''')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
anchor="onTap: _busy ? null : () => _x11('importGame234'),\n          )),"
edit(ui,anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('فحص ملف لعبة EXE (دون تشغيل)', 'Inspect game EXE (no execution)')),
            subtitle: Text(t('فحص PE ومعمارية x86/x64 وبصمة SHA-256؛ ليس اختبار توافق التشغيل.', 'Check PE, x86/x64 architecture and SHA-256; not a runtime compatibility test.')),
            onTap: _busy ? null : () => _x11('inspectGameExe235'),
          )),""")
d=ui.read_text().replace("اختبار حتى 24 حركة؛ 90 ثانية للنواة أو النواتين و45 ثانية للأربع نوى.","حتى 24 حركة؛ 45 ثانية للنقل الخام أو أربع نوى، وإلا 90 ثانية.").replace("Up to 24 movements; 90-second minimum for 1/2 vCPU, 45 for 4 vCPU.","Up to 24 movements; 45 seconds for Raw XWD or 4 vCPU, otherwise 90.")
ui.write_text(d)
(root/"GameExe235.kt").write_text('''package com.playforge.playforge

import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest

/** Read-only PE preflight. Never launches, copies, installs, or loads a selected executable. */
internal object GameExe235 {
    private const val HEADER_CAP=1048576
    private const val MAX_BYTES=536870912L
    fun inspect(input:InputStream):String {
        val header=ByteArray(HEADER_CAP)
        val chunk=ByteArray(65536)
        val md=MessageDigest.getInstance("SHA-256")
        var n=0L
        while(true) {
            val count=input.read(chunk)
            if(count==-1) break
            require(count>0 && n+count<=MAX_BYTES) { "File is empty, unreadable, or exceeds 512 MiB" }
            if(n<HEADER_CAP) chunk.copyInto(header,n.toInt(),0,minOf(count,HEADER_CAP-n.toInt()))
            md.update(chunk,0,count)
            n+=count
        }
        val available=minOf(n,HEADER_CAP.toLong()).toInt()
        require(available>=64) { "Truncated DOS header" }
        val b=ByteBuffer.wrap(header).order(ByteOrder.LITTLE_ENDIAN)
        fun u16(i:Int)=b.getShort(i).toInt() and 65535
        fun u32(i:Int)=b.getInt(i).toLong() and 0xffffffffL
        require(u16(0)==0x5a4d) { "Not a Windows MZ executable" }
        val off=u32(60)
        require(off>=64 && off+24<=available) { "PE header out of bounds" }
        val p=off.toInt()
        require(u32(p)==0x4550L) { "Invalid PE signature" }
        val machine=u16(p+4)
        val sections=u16(p+6)
        val opt=u16(p+20)
        val flags=u16(p+22)
        require(sections in 1..96 && opt>=96 && p+24L+opt+40L*sections<=available)
        require(flags and 2 != 0 && flags and 0x2000 == 0) { "Not an EXE image (DLL or non-executable)" }
        val o=p+24
        val magic=u16(o)
        val architecture=when {
            machine==0x14c && magic==0x10b -> "x86 / PE32"
            machine==0x8664 && magic==0x20b && opt>=112 -> "x64 / PE32+"
            machine==0xaa64 && magic==0x20b && opt>=112 -> "ARM64 / PE32+ (not x86 guest)"
            else -> error("Unsupported PE machine or optional header")
        }
        val entry=u32(o+16)
        val imageSize=u32(o+56)
        val headers=u32(o+60)
        require(entry>0 && entry<imageSize && headers in (p+24L+opt+40L*sections)..n)
        var entryExecutable=false
        for(i in 0 until sections) {
            val s=o+opt+40*i
            val vsize=u32(s+8); val va=u32(s+12)
            val size=u32(s+16); val ptr=u32(s+20)
            require(va+maxOf(vsize,size)<=imageSize)
            require(size==0L || (ptr>=headers && ptr+size<=n)) { "Truncated section" }
            if(entry>=va && entry<va+maxOf(vsize,size) && u32(s+36) and 0x20000000L != 0L) entryExecutable=true
        }
        require(entryExecutable) { "Entry point not in an executable section" }
        val sha=md.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
        return "PLAYFORGE_EXE235_PREFLIGHT_OK\\nArchitecture: "+architecture+"\\nBytes: "+n+
            "\\nSections: "+sections+"\\nSHA-256: "+sha+"\\nRead-only header inspection; no execution or compatibility claim."
    }
}
''')
PY
git diff --check
cat > "$RUNNER_TEMP/Exe235Test.kt" <<'KT'
package com.playforge.playforge
import java.io.ByteArrayInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import com.playforge.playforge.GameSessionPolicy221.Direction
fun main() {
    val raw=ByteArray(1024)
    val b=ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN)
    b.putShort(0,0x5a4d.toShort()); b.putInt(60,128); b.putInt(128,0x4550)
    b.putShort(132,0x8664.toShort()); b.putShort(134,1); b.putShort(148,112); b.putShort(150,2)
    val o=152
    b.putShort(o,0x20b); b.putInt(o+16,4096); b.putInt(o+56,8192); b.putInt(o+60,512)
    val s=o+112
    b.putInt(s+8,512); b.putInt(s+12,4096); b.putInt(s+16,512); b.putInt(s+20,512); b.putInt(s+36,0x20000000)
    fun checkPe(v:ByteArray)=GameExe235.inspect(ByteArrayInputStream(v))
    check(checkPe(raw).contains("x64 / PE32+"))
    for(v in listOf(raw.copyOf(63),raw.copyOf(600),raw.clone().apply{this[0]=0},raw.clone().apply{ByteBuffer.wrap(this).order(ByteOrder.LITTLE_ENDIAN).putShort(150,0x2002.toShort())})) {
        check(runCatching { checkPe(v) }.isFailure)
    }
    val p=GameSessionPolicy221(GameLimits221.QUAD_COMPARE)
    p.guestReady(1)
    for(i in 0..20) {
        val r=p.frameReply(i,100L,false); p.frameReplyWritten(r,100L)
    }
    p.press(Direction.RIGHT);p.guestDown(1,Direction.RIGHT);p.release();p.guestUp(1,Direction.RIGHT);p.guestMovementComplete(1,Direction.RIGHT)
    p.guestReady(2);p.stopControls();p.guestControlStop(2)
    for(i in 21..31) {
        val r=p.frameReply(i,45099L,true);check(!r.stop);p.frameReplyWritten(r,45099L)
    }
    val r=p.frameReply(32,45100L,true);check(r.stop);p.frameReplyWritten(r,45100L);p.guestStreamStop(32)
    println("PLAYFORGE_235_EXE_PREFLIGHT_AND_RAW_STOP_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameExe235.kt" "$base/GameSessionPolicy221.kt" "$RUNNER_TEMP/Exe235Test.kt" -include-runtime -d "$RUNNER_TEMP/exe235.jar"
java -jar "$RUNNER_TEMP/exe235.jar"
