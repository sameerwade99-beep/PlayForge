import ast,pathlib,re,subprocess
p=pathlib.Path(__file__).with_name('patch438.py');tree=ast.parse(p.read_text())
setup=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='setup' for t in n.targets))
collision=re.search(r"if LC_ALL=C awk -F '\\t' '([^']+)' /pf355-manifest.tsv;",setup)[1]
names=re.search(r"if ! LC_ALL=C awk -F '\\t' '([\s\S]*?)' /pf355-manifest.tsv >",setup)[1]
def run(program,paths):
 text=''.join('%d\t1\t%s\n'%(i+1,x) for i,x in enumerate(paths))
 return subprocess.run(['awk','-F','\t',program],input=text,text=True,capture_output=True)
good=['DirectRead355.exe','data/large.rpf','data/empty.rpf']
assert run(collision,good).returncode!=0
assert set(run(names,good).stdout.splitlines())=={'DirectRead355.exe','data'}
assert run(names,good).returncode==0
for p in ['user','user/file','User/x','USER/x','uSeR/x']:
 assert run(collision,good+[p]).returncode==0
 assert run(names,good+[p]).returncode!=0
assert run(collision,good+['data/user/x']).returncode!=0 and run(names,good+['data/user/x']).returncode==0
for bad in [['Data/x','data/y'],['../x'],['a b/x'],['é/x'],['a\\b/x'],['x'*256+'/y'],['root%d/x'%i for i in range(129)]]:
 assert run(names,bad).returncode!=0,bad
print('PF438_EXACT_MANIFEST_VIEW_ABSENT_COLLISION_CASE_NAME_COUNT_NEGATIVES_PASS')
