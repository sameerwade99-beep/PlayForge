from pathlib import Path
import re
import sys
directory = Path(sys.argv[1])
def read(name):
    data = (directory/(name+'.log')).read_text(errors='replace').replace('\r','')
    data = re.sub(r'\x1b\[\?25[lh]', '', data)
    assert 'reboot: Power down' in data, name
    assert not re.search(r'Kernel panic|Oops:|BUG: unable to handle page fault|PLAYFORGE_VM_WINE_FAILED', data, re.I), name
    return data.splitlines()
positive = read('game')
expected = ['PF307B_DATA_DISK_READ_ONLY_OK','PF307B_GUEST_PAYLOAD_HASHES_OK',
            'PLAYFORGE_VM_ROOT_DISK_MOUNT_OK','PLAYFORGE_VM_WINE_VERSION_OK',
            'PLAYFORGE_VM_WINE_PREFIX_OK','PLAYFORGE_VM_WINDOWS_CMD_OK',
            'PLAYFORGE_VM_PE64_ARITHMETIC_OK','PLAYFORGE_VM_PE32_ARITHMETIC_OK',
            'PF307B_GUEST_PROFILE_OK','PF307B_WINE_EXTERNAL_OK',
            'PF307B_WINE_RESULT_FILE_OK','PLAYFORGE_VM_WINE_FIXED_TESTS_OK']
assert all(positive.count(m)==1 for m in expected), [(m, positive.count(m)) for m in expected]
assert [positive.index(m) for m in expected] == sorted(positive.index(m) for m in expected)
assert 'wine-11.0' in positive
assert 'PF307B_TAMPER_REJECTED_BEFORE_WINE' not in positive
negative = read('tampered')
assert [m for m in negative if m.startswith('PF307B_')] == [
    'PF307B_DATA_DISK_READ_ONLY_OK','PF307B_TAMPER_REJECTED_BEFORE_WINE']
assert not any(m.startswith('PLAYFORGE_VM_WINE_') for m in negative)
print('PF307B_WINE11_EXTERNAL_DISK_HOST_OK')
