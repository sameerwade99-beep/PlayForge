#!/usr/bin/env python3
import pathlib, subprocess,tempfile,os,stat,re
here=pathlib.Path(__file__).resolve().parent
binpath=here/'memory_policy444'; injected=here/'memory_policy444-injected'
name='synthetic-memory-policy.bin'
def test(exe,prepare=None,args=(),mode=0o700):
 with tempfile.TemporaryDirectory(prefix='pf444-host-') as d:
  p=pathlib.Path(d); os.chmod(p,mode)
  if prepare: prepare(p)
  result=subprocess.run([str(exe),*args],cwd=p,capture_output=True,text=True,timeout=5)
  before={q.name:(q.is_symlink(),q.readlink().as_posix() if q.is_symlink() else q.read_bytes()) for q in p.iterdir()}
  return result,before
def proof(r):
 assert r.returncode==0,r
 s=r.stdout.splitlines()
 cases=[x for x in s if x.startswith('PF444_CASE ')]
 assert len(cases)==3,cases
 for c in ('FILE_CLEAN_R_TO_RX','FILE_DIRTY_RW_TO_RX','ANON_DIRTY_RW_TO_RX'):
  assert sum(f'name={c} ' in x for x in cases)==1
  assert sum(f'PF444_UNMAP case={c} rc=0 errno=0'==x for x in s)==1
  assert sum(f'PF444_MAP case={c} phase=before status=observed' in x for x in s)==1
  assert sum(f'PF444_MAP case={c} phase=after status=observed' in x for x in s)==1
 assert s.count('PF444_SYNTHETIC_FILE_BYTES_UNCHANGED')==1
 assert s.count('PF444_SYNTHETIC_FILE_REMOVED')==1
 assert s[-1]=='PF444_POLICY_CLASSIFICATION_COMPLETE_NOT_GAME_OR_SELINUX_ATTRIBUTION'
 return cases
r,files=test(binpath); cases=proof(r); assert not files
print('PF444_REAL_HOST_MPROTECT_CLASSIFICATION_NOT_ANDROID'); print(r.stdout,end='')
r,files=test(injected); cs=proof(r);assert not files
assert all('mprotect_rc=-1 mprotect_errno=13 bytes_never_executed=1' in x for x in cs)
print('PF444_INJECTED_EACCES_NEGATIVE_ALL_THREE_INDEPENDENT_NO_FALLBACK')
r,files=test(binpath,args=('forbidden',));assert r.returncode==20 and not files
print('PF444_NEGATIVE_EXTRA_ARG_PASS')
r,files=test(binpath,mode=0o755);assert r.returncode==22 and not files
print('PF444_NEGATIVE_NONPRIVATE_CWD_PASS')
def prior(p):
 (p/name).write_bytes(b'ORIGINAL-SENTINEL')
r,files=test(binpath,prior);assert r.returncode==23 and files=={name:(False,b'ORIGINAL-SENTINEL')}
print('PF444_NEGATIVE_EXISTING_FILE_UNTOUCHED_PASS')
def symlink(p):
 (p/'target').write_bytes(b'NEVER_WRITE'); (p/name).symlink_to('target')
r,files=test(binpath,symlink);assert r.returncode==23 and files=={'target':(False,b'NEVER_WRITE'),name:(True,'target')}
print('PF444_NEGATIVE_SYMLINK_UNTOUCHED_PASS')
r,files=test(here/'memory_policy444-mmap-injected')
assert r.returncode==24 and 'name=FILE_CLEAN_R_TO_RX mmap_rc=-1 mmap_errno=12 mprotect=not_attempted' in r.stdout
assert 'PF444_POLICY_CLASSIFICATION_COMPLETE' not in r.stdout and 'PF444_SYNTHETIC_FILE_REMOVED' in r.stdout and not files
assert r.stdout.count('PF444_CASE ')==3
print('PF444_NEGATIVE_INJECTED_MMAP_FAILURE_FAIL_CLOSED_CLEANUP_PASS')
print('PF444_ALL_HOST_TESTS_PASS_NO_MAPPED_BYTE_EXECUTION')
