package com.playforge.playforge

import android.content.ContentResolver
import android.net.Uri
import android.os.ParcelFileDescriptor
import android.provider.DocumentsContract
import android.system.Os
import android.system.OsConstants
import java.io.IOException

/** Opens only an enumerated document under the user's existing persistable read-only grant.
 * Never resolves to guessed raw paths, requests storage-wide permissions, creates files or writes.
 * Non-seekable document providers and device disconnects fail closed. */
internal class SafGameSource355 private constructor(
    private val resolver: ContentResolver,
    private val grant: Uri,
    private val pfd: ParcelFileDescriptor
): DirectGameSource355.Source {
    private var closed=false
    private fun permission() {
        if(closed || !resolver.persistedUriPermissions.any { it.uri==grant && it.isReadPermission })
            throw IOException("Game storage access expired or disconnected")
    }
    override fun identity(): DirectGameSource355.Identity {
        permission()
        val s=Os.fstat(pfd.fileDescriptor)
        if(!OsConstants.S_ISREG(s.st_mode) || s.st_size<0) throw IOException("Game document is not a seekable regular file")
        return DirectGameSource355.Identity(s.st_size,"${s.st_dev}:${s.st_ino}:${s.st_mtime}:${s.st_ctime}")
    }
    override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int {
        permission()
        require(offset>=0 && start>=0 && count in 0..DirectGameSource355.CHUNK && start<=target.size && count<=target.size-start)
        require(offset<=Long.MAX_VALUE-count)
        return try { Os.pread(pfd.fileDescriptor,target,start,count,offset) }
               catch (e: Exception) { throw IOException("Could not read selected game document",e) }
    }
    override fun close() { if(!closed){closed=true;pfd.close()} }
    companion object {
        fun open(resolver:ContentResolver, grant:Uri, selected:Uri, enumerated:Set<Uri>):SafGameSource355 {
            require(grant.scheme=="content" && selected.scheme=="content" && grant.authority==selected.authority)
            require(selected in enumerated) { "Document was not enumerated by the selected library" }
            require(resolver.persistedUriPermissions.any { it.uri==grant && it.isReadPermission }) { "Missing persisted read grant" }
            if(DocumentsContract.isTreeUri(grant)) {
                val parent=DocumentsContract.buildDocumentUriUsingTree(grant,DocumentsContract.getTreeDocumentId(grant))
                require(DocumentsContract.isChildDocument(resolver,parent,selected)) { "Document outside selected game folder" }
            } else {
                require(grant==selected) { "Single document grant mismatch" }
            }
            val pfd=resolver.openFileDescriptor(selected,"r") ?: throw IOException("Could not open selected source")
            val source=SafGameSource355(resolver,grant,pfd)
            try {
                val identity=source.identity()
                require(identity.size<=DirectGameSource355.MAX_BYTES) { "Game document exceeds source size limit" }
                // Explicitly reject provider pipes and other non-seekable descriptors.
                Os.lseek(pfd.fileDescriptor,0,OsConstants.SEEK_CUR)
                return source
            } catch(e:Exception) {
                source.close()
                throw e
            }
        }
    }
}
