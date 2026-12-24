"""Independent negative fixtures for exact predecessor inventory/data gate."""
import hashlib,io,unittest,zipfile,warnings
from verify_predecessor import compare,RENDERER,GUEST
def ident(x):return len(x),hashlib.sha256(x).hexdigest()
def archive(rows):
    f=io.BytesIO()
    with warnings.catch_warnings(),zipfile.ZipFile(f,"w") as z:
        warnings.simplefilter("ignore")
        for n,b in rows:z.writestr(n,b)
    f.seek(0);return zipfile.ZipFile(f)
class Gate(unittest.TestCase):
    def setUp(self):
        self.old={RENDERER:b"old renderer",GUEST:b"old guest","assets/diagnostic/unchanged.bin":b"preserved","assets/library/test.bin":b"library","assets/licenses/test.txt":b"license","lib/arm64-v8a/libother.so":b"engine","lib/arm64-v8a/libapp.so":b"old app"}
        self.new={**self.old,RENDERER:b"correct renderer",GUEST:b"correct guest","lib/arm64-v8a/libapp.so":b"new app"}
        self.pins={n:(ident(self.old[n]),ident(self.new[n])) for n in (RENDERER,GUEST)}
    def verify(self,old,new,ok=False):
        oldrows=list(old.items()) if isinstance(old,dict) else old
        newrows=list(new.items()) if isinstance(new,dict) else new
        with archive(oldrows) as a,archive(newrows) as b:
            if ok:
                result=compare(a,b,self.pins);self.assertEqual(set(result["exact_changes"]),{RENDERER,GUEST})
            else:
                with self.assertRaises(AssertionError):compare(a,b,self.pins)
    def test_exact(self): self.verify(self.old,self.new,True)
    def test_wrong_old_renderer(self): self.verify({**self.old,RENDERER:b"bad"},self.new)
    def test_wrong_new_renderer(self): self.verify(self.old,{**self.new,RENDERER:b"bad"})
    def test_wrong_old_guest(self): self.verify({**self.old,GUEST:b"bad"},self.new)
    def test_wrong_new_guest(self): self.verify(self.old,{**self.new,GUEST:b"bad"})
    def test_unrelated_native(self):self.verify(self.old,{**self.new,"lib/arm64-v8a/libother.so":b"bad"})
    def test_unrelated_asset(self):self.verify(self.old,{**self.new,"assets/diagnostic/unchanged.bin":b"bad"})
    def test_unrelated_library(self):self.verify(self.old,{**self.new,"assets/library/test.bin":b"bad"})
    def test_unrelated_license(self):self.verify(self.old,{**self.new,"assets/licenses/test.txt":b"bad"})
    def test_missing_guest(self):self.verify(self.old,{n:b for n,b in self.new.items() if n!=GUEST})
    def test_extra_protected(self):self.verify(self.old,{**self.new,"assets/diagnostic/new.bin":b"bad"})
    def test_duplicate_entry(self):self.verify(self.old,list(self.new.items())+[(RENDERER,self.new[RENDERER])])
if __name__=="__main__":unittest.main()
