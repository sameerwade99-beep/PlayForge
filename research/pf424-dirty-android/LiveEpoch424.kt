package com.playforge.playforge

import java.util.concurrent.atomic.AtomicReference

/** Identity rather than geometry equality: a new Surface object/epoch can
 * have the same dimensions and must not reuse an old displayed buffer. */
internal class LiveEpoch424<T:Any> {
    private val published=AtomicReference<T?>(null)
    fun publish(epoch:T){published.set(epoch)}
    fun clear(){published.set(null)}
    fun current():T?=published.get()
    fun requireCurrent(expected:T,valid:()->Boolean){
        check(published.get()===expected&&valid()&&published.get()===expected){
            "Live surface epoch changed"
        }
    }
    fun needsFull(first:Boolean,previous:T?,current:T,bitmapSequence:Long,displayedSequence:Long):Boolean=
        first||previous!==current||bitmapSequence!=displayedSequence
}
