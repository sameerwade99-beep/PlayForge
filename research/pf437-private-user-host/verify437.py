import pathlib,sys,re,json
d=pathlib.Path(sys.argv[1])/'evidence';lines=(d/'guest.log').read_text().splitlines()
def one(pattern):
 xs=[x for x in lines if re.fullmatch(pattern,x)];assert len(xs)==1,(pattern,len(xs));return xs[0]
cap=one(r'PF437_PRIVATE_LOOP_CAP_OK backing=8388608 filesystem=[1-9][0-9]*')
assert int(cap.split('filesystem=')[1])<=8388608
ready=one(r'PF437_RO_PROJECTION_READY source_binds=2 user_only_rw=1')
neg=one(r'PF437_UID1000_RO_TRAVERSAL_CHMOD_NOSYMFOLLOW_DENIED')
win1=one(r'PF318_APP_LOG: PF437_WIN64_RELATIVE_USER_CREATE_ATOMIC_RENAME_READBACK_PASS')
win2=one(r'PF318_APP_LOG: PF437_WIN64_SOURCE_TRAVERSAL_ROOT_SYMLINK_READ_WRITE_DENIED')
win3=one(r'PF318_APP_LOG: PF437_WIN64_PRIVATE_CAP_ENOSPC_PASS bytes=[1-9][0-9]* error=(39|112)')
assert int(re.search(r'bytes=(\d+)',win3)[1])<=8388608
root=one(r'PF437_WINDOWS_PROFILE_READBACK_SOURCE_BIND_IDENTITIES_CAP_OK')
clean=one(r'PF437_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN')
order=['PF355_DIRECT_SOURCE_MOUNT_READY','PF355_DIRECT_ENTRY_READY',cap,ready,neg,'PF315_GUEST_EXEC_BEGIN','PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0',win1,win2,win3,root,clean,'PF355_DIRECT_SOURCE_UNMOUNTED','PF315_GUEST_SESSION_COMPLETE']
assert all(lines.count(x)==1 for x in order)
assert [lines.index(x) for x in order]==sorted(lines.index(x) for x in order)
assert not any('PF437_WIN64_STORAGE_FAIL' in x for x in lines)
print('PF437_ACTUAL_WINDOWS_PRIVATE_USER_ONLY_CAP_AND_RO_PROJECTION_CLEAN_PASS',cap,ready,win3)
