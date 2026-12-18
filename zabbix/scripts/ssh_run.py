import pty, os, select, sys, time

def run(cmd, timeout=25):
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp("ssh", ["ssh","-o","StrictHostKeyChecking=no","-o","ConnectTimeout=8",
                          "-o","PreferredAuthentications=password","-o","PubkeyAuthentication=no",
                          "__WMSDB_SSH_USER__@192.168.12.153", cmd])
    else:
        out = b""; start = time.time(); authed = False
        while time.time() - start < timeout:
            r,_,_ = select.select([fd],[],[],0.5)
            if r:
                try:
                    c = os.read(fd, 8192)
                    if not c: break
                    out += c
                    if b"assword" in out and not authed:
                        os.write(fd, b"__WMSDB_SSH_PWD__\r"); authed = True
                except OSError: break
        os.close(fd)
        try: os.waitpid(pid, os.WNOHANG)
        except Exception: pass
        return out.decode("utf-8", errors="replace")

cmd = sys.argv[1] if len(sys.argv) > 1 else "whoami"
res = run(cmd)
lines = [l for l in res.splitlines() if "assword" not in l and "Permanently added" not in l]
print("\n".join(lines))
