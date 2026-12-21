"""PF334A: change exactly two literals in the reviewed 330 guest."""
from pathlib import Path
import sys

PAIRS = (
    (b"LP_NUM_THREADS=2", b"LP_NUM_THREADS=4"),
    (b"llvmpipe,threads=2,resolution=640x360,audio=Dummy",
     b"llvmpipe,threads=4,resolution=640x360,audio=Dummy"),
)

def adapt(data):
    for old, new in PAIRS:
        assert data.count(old) == 1, old
        data = data.replace(old, new)
    return data

if __name__ == "__main__":
    p = Path(sys.argv[1])
    p.write_bytes(adapt(p.read_bytes()))
