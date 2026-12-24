package com.playforge.playforge
import java.io.File
import java.io.InputStream
import java.io.RandomAccessFile
import java.security.MessageDigest
import java.util.Locale

/** Metadata-only control volume for a future direct route. It never accepts game source streams.
 * Original data/scratch guard semantics remain meaningful: the volume contains only a fixed
 * verified control PE, bounded padding and authenticated selected-entry/manifest metadata. */
internal object DirectControl355 {
    const val CONTROL_ENTRY="Direct3D.exe"
    const val TABLE="pf355-manifest.tsv"
    const val ENTRY="pf355-entry.txt"
    const val FIXTURE_SHA="a403a98dd6d9f228f515af072b4984c5c937ed3fdedcd15ae37c418e4419e915"
    const val FIXTURE_BYTES=486518L
    const val PADDING=67108864L
    const val MAX_METADATA=16L*1024*1024
    data class Proof(val disk:File,val sums:File,val bytes:Long,val sha256:String,val sumsSha256:String)
    private fun hash(f:File):String {
        val d=MessageDigest.getInstance("SHA-256")
        f.inputStream().use { i->val b=ByteArray(1024*1024);while(true){val n=i.read(b);if(n<0)break;check(n>0);d.update(b,0,n)} }
        return d.digest().joinToString(""){"%02x".format(it.toInt() and 255)}
    }
    fun validate(table:File,entry:String){
        require(table.isFile && table.length() in 1..MAX_METADATA)
        require(GameStage306.relative(entry)==entry && entry.lowercase(Locale.ROOT).endsWith(".exe"))
        val names=HashSet<String>();val ids=HashSet<Int>();var total=0L;var selected=0
        table.bufferedReader(Charsets.UTF_8).useLines{lines->
            lines.forEach { line ->
                val f=line.split('\t');require(f.size==3)
                val id=f[0].toInt();val size=f[1].toLong();val name=f[2]
                require(id>0 && ids.add(id) && ids.size<=10000)
                require(size in 0..DirectGameSource355.MAX_BYTES-total);total+=size
                require(GameStage306.relative(name)==name && names.add(name.lowercase(Locale.ROOT)))
                if(name==entry){selected++;require(size>=64)}
            }
        }
        require(selected==1 && ids.isNotEmpty())
        require(ids==(1..ids.size).toSet())
    }
    fun pack(parent:File,table:File,entry:String,fixture:()->InputStream,space:()->Unit):Proof{
        validate(table,entry)
        require(parent.isDirectory&&parent.canonicalFile==parent.absoluteFile)
        val files=File(parent,"control-files")
        val disk=File(parent,"game.raw");val sums=File(parent,"expected.sha256")
        check(!files.exists()&&!disk.exists()&&!sums.exists())
        check(files.mkdir())
        try{
            val control=File(files,CONTROL_ENTRY)
            check(control.createNewFile())
            fixture().use { i->control.outputStream().use { o->
                val b=ByteArray(65536);var total=0L
                while(true){val n=i.read(b);if(n<0)break;check(n>0&&total+n<=FIXTURE_BYTES);o.write(b,0,n);total+=n}
                check(total==FIXTURE_BYTES);o.fd.sync()
            } }
            check(hash(control)==FIXTURE_SHA)
            val padding=File(files,"fixture.dat")
            check(padding.createNewFile())
            RandomAccessFile(padding,"rw").use{it.setLength(PADDING);it.fd.sync()}
            val manifest=File(files,TABLE);check(manifest.createNewFile())
            table.inputStream().use { input->manifest.outputStream().use { output->
                val b=ByteArray(65536);var total=0L
                while(true){val n=input.read(b);if(n<0)break;check(n>0&&total+n<=MAX_METADATA);output.write(b,0,n);total+=n}
                output.fd.sync()
            } }
            check(hash(table)==hash(manifest))
            validate(manifest,entry)
            val entryFile=File(files,ENTRY);check(entryFile.createNewFile())
            entryFile.writeText(entry+"\n",Charsets.UTF_8)
            val rows=listOf(control,padding,manifest,entryFile).map{GameDisk307.Entry(it.name,it.length(),hash(it))}
            val planned=GameDisk307.diskBytes(rows)
            check(planned> PADDING&&planned<=(PADDING+MAX_METADATA+(2L shl 20)))
            val proof=GameDisk307.write(files,rows,disk,sums,space)
            check(proof.bytes==planned)
            return Proof(disk,sums,proof.bytes,proof.sha256,proof.checksumsSha256)
        }catch(e:Exception){
            if(disk.exists())disk.delete()
            if(sums.exists())sums.delete()
            throw e
        }finally{
            check(files.deleteRecursively()){"Control workspace cleanup failed"}
        }
    }
}
