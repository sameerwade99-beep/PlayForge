package com.playforge.playforge
import java.io.ByteArrayInputStream
import java.io.IOException

fun main(args:Array<String>){
    val prefix="PF355_HOST_CHILD_PID="
    fun parse(line:String)=DirectChild355.readPidLine(ByteArrayInputStream(line.toByteArray()),{true},200)
    check(parse(prefix+"123\n")==123)
    for(bad in listOf("garbage\n",prefix+"0\n",prefix+"-1\n",prefix+"2147483648\n",prefix+"1x\n",prefix+"1\r\n",prefix+"1".repeat(70)+"\n")){
        check(runCatching{parse(bad)}.exceptionOrNull() is IOException)
    }
    check(runCatching{DirectChild355.readPidLine(ByteArrayInputStream(byteArrayOf()),{false},200)}.exceptionOrNull() is IOException)
    check(runCatching{DirectChild355.readPidLine(ByteArrayInputStream(byteArrayOf()),{true},30)}.exceptionOrNull() is IOException)
    check(runCatching{DirectChild355.readPidLine(ByteArrayInputStream(byteArrayOf()),{true},200){error("cancel")}}.exceptionOrNull()?.message=="cancel")
    val cmd=ProcessBuilder(args[0],args[1],args[2],"a b; \"quoted\" \$literal")
    val p=DirectChild355.wrap(cmd,"/bin/sh").start()
    try{
        val pid=DirectChild355.readPid(p)
        println("EXPECTED_PID=$pid")
        System.out.flush()
        check(p.inputStream.bufferedReader().readLine()=="UNCHANGED_STDOUT")
        check(p.waitFor()==0)
        println("PF355_CHILD_PID_HANDSHAKE_OK")
    }finally{p.destroyForcibly()}
}
