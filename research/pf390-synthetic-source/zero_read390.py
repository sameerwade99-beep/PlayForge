"""Strict no-source Unix endpoint: clean EOF only, no data served."""
import os,socket,struct,sys
path=sys.argv[1];assert not os.path.exists(path)
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
    s.bind(path);os.chmod(path,0o600);s.listen(1)
    print("PF390_ZERO_READ_SERVER_READY",flush=True)
    s.settimeout(600)
    conn,_=s.accept()
    with conn:
        conn.settimeout(600)
        first=conn.recv(1)
        if first:
            try:conn.sendall(struct.pack(">III",0x50463535,1,0))
            except OSError:pass
            print("PF390_FORBIDDEN_GUEST_READ headers=1 bytes_served=0 rejected=1",flush=True)
            raise SystemExit(91)
        print("PF390_TRANSPORT_CLEAN_EOF headers=0 bytes_served=0 rejected=0",flush=True)
