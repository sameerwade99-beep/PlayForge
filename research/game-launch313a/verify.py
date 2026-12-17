from pathlib import Path
import re,sys
root=Path(sys.argv[1])
def load(name):
    s=(root/name).read_text(errors='replace').replace('\r','')
    s=re.sub(r'\x1b\[\?25[lh]','',s)
    assert 'reboot: Power down' in s and not re.search(r'Kernel panic|Oops:|BUG: unable to handle page fault|PLAYFORGE_VM_WINE_FAILED',s,re.I),name
    return s.splitlines()
expected=['PF309_DATA_DISK_READ_ONLY_OK','PF309_RAW_DISK_HASH_OK','PF309B_SCRATCH_FORMATTED_IN_GUEST','PF309_DISPOSABLE_GAME_STORAGE_OK','PF309_GAME_FILES_VERIFIED','PLAYFORGE_VM_ROOT_DISK_MOUNT_OK','PLAYFORGE_VM_WINE_VERSION_OK','PLAYFORGE_VM_WINE_PREFIX_OK','PLAYFORGE_VM_WINDOWS_CMD_OK','PLAYFORGE_VM_PE64_ARITHMETIC_OK','PLAYFORGE_VM_PE32_ARITHMETIC_OK','PF309_GUEST_PROFILE_OK','PF307B_WINE_EXTERNAL_OK','PF309_SELECTED_EXE_AND_SIBLINGS_OK','PLAYFORGE_VM_WINE_FIXED_TESTS_OK']
for name in ('root.log','nested.log'):
    lines=load(name)
    assert all(lines.count(m)==1 for m in expected),[(m,lines.count(m)) for m in expected]
    assert [lines.index(m) for m in expected]==sorted(lines.index(m) for m in expected)
    assert 'wine-11.0' in lines and 'PF309_TAMPER_REJECTED_BEFORE_EXTRACT' not in lines
    print('PF309_PROFILE_PASS',name)
negative=load('tampered.log')
assert [m for m in negative if m.startswith('PF309_')]==['PF309_DATA_DISK_READ_ONLY_OK','PF309_TAMPER_REJECTED_BEFORE_EXTRACT']
assert 'PF309B_SCRATCH_FORMATTED_IN_GUEST' not in negative
assert not any(m.startswith('PLAYFORGE_VM_WINE_') for m in negative)
assert (root/'root/entry').read_text().strip() == 'Probe Root.exe'
assert (root/'nested/entry').read_text().strip() == "Nested $ Data/Probe 'Two'.exe"
assert (root/'root/disk.sha256').read_text() != (root/'nested/disk.sha256').read_text()
assert (root/'root/disk.bytes').read_text() != (root/'nested/disk.bytes').read_text()
assert len((root/'root/expected.sha256').read_text().splitlines()) == 4
assert len((root/'nested/expected.sha256').read_text().splitlines()) == 6
assert {p.name for p in (root/'trusted-scripts').iterdir()} == {'init','init-original','init-guest'}
print('PF313A_VARIABLE_SESSION_WINE_HOST_OK')
