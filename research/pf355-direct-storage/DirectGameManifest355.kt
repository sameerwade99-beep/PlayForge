package com.playforge.playforge

import java.io.Closeable
import java.io.IOException
import java.util.Locale

/** Immutable manifest of approved game documents with bounded open handles.
 * Source entries are supplied by existing SAF enumeration; no guest-controlled path is opened.
 * Manifest construction scans bytes in place, and chunk pins authenticate subsequent random reads. */
internal class DirectGameManifest355 private constructor(
    private val entries: List<Entry>, private val pins: Map<Int,DirectGameSource355.Pin>
):Closeable {
    data class Candidate(val path:String,val bytes:Long,val open:()->DirectGameSource355.Source)
    data class Entry(val id:Int,val path:String,val bytes:Long)
    private val factories=HashMap<Int,()->DirectGameSource355.Source>()
    private val handles=LinkedHashMap<Int,DirectGameSource355.Source>(16,0.75f,true)
    private var closed=false
    fun files():List<Entry> = entries.toList()
    @Synchronized fun read(id:Int,offset:Long,count:Int):ByteArray {
        if(closed)throw IOException("Game session closed")
        try {
            val pin=pins[id]?:throw IOException("Unapproved file handle")
            val src=handles[id] ?: run {
                if(handles.size>=16) {
                    val oldest=handles.entries.iterator()
                    val victim=oldest.next()
                    victim.value.close();oldest.remove()
                }
                val opened=factories.getValue(id).invoke()
                handles[id]=opened
                opened
            }
            return DirectGameSource355.read(src,pin,offset,count)
        } catch(e:Exception) {
            close()
            throw e
        }
    }
    @Synchronized override fun close() {
        if(!closed){
            closed=true
            handles.values.forEach{runCatching{it.close()}}
            handles.clear()
            factories.clear()
        }
    }
    companion object {
        private fun safeRelative(p:String):Boolean {
            if(p.isEmpty()||p.length>4096||p.startsWith('/')||p.contains('\\')||p.contains(':')||
                p.any{it.code<32||it.code==127}) return false
            return p.split('/').all{it.isNotEmpty() && it!="." && it!=".." && !it.endsWith('.') && !it.endsWith(' ')}
        }
        fun build(candidates:List<Candidate>,cancel:()->Unit={}):DirectGameManifest355 {
            require(candidates.size in 1..10000)
            var total=0L
            val names=HashSet<String>()
            for(c in candidates) {
                require(safeRelative(c.path)){"Unsafe game path"}
                require(names.add(c.path.lowercase(Locale.ROOT))){"Duplicate case-insensitive game path"}
                require(c.bytes in 0..DirectGameSource355.MAX_BYTES-total){"Game source exceeds aggregate size limit"}
                total+=c.bytes
            }
            for(name in names) {
                val parts=name.split('/')
                for(i in 1 until parts.size)
                    require(parts.take(i).joinToString("/") !in names){"File/directory path collision"}
            }
            val sorted=candidates.sortedBy{it.path}
            val pins=HashMap<Int,DirectGameSource355.Pin>()
            val entries=ArrayList<Entry>()
            val factories=HashMap<Int,()->DirectGameSource355.Source>()
            for((index,c) in sorted.withIndex()) {
                cancel()
                val id=index+1
                val pin=c.open().use{
                    require(it.identity().size==c.bytes){"Selected game file size changed"}
                    DirectGameSource355.pin(it,cancel)
                }
                require(pin.identity.size==c.bytes)
                pins[id]=pin;entries.add(Entry(id,c.path,c.bytes));factories[id]=c.open
            }
            return DirectGameManifest355(entries,pins).also{it.factories.putAll(factories)}
        }
    }
}
