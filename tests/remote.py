# Tests the remote against a pretend Roku; nothing is sent to a real TV.
import atexit, builtins, http.server, threading, subprocess, os, pty, time
bad=[]
def print(*a):
    builtins.print(*a, flush=True)
    if a[0]=="FAIL": bad.append(a)
atexit.register(lambda: bad and os._exit(1))
log=[]; deny=False
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def out(s,b,c=200): s.send_response(c); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s): log.append(s.path); s.out(b"", 403 if deny else 200)
    def do_GET(s):
        if s.path in ("/query/media-player","/query/audio-device"): return s.out(b"",404)
        s.out({"/query/apps":b'<apps><app id="12">Netflix</app><app id="99">Jellyfin</app><app id="5">Net Radio</app></apps>',
          "/query/active-app":b'<active-app><app id="12">Netflix</app></active-app>',
          "/query/device-info":b'<device-info><model-name>Fake</model-name><software-version>15.1</software-version><power-mode>PowerOn</power-mode></device-info>'}[s.path])
v=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=v.serve_forever,daemon=True).start()
env={**os.environ,"ROKU_TEST":f"127.0.0.1:{v.server_port}"}; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","roku")
def t(name,args,want,code=0,text=""):
    log.clear(); p=subprocess.run([R,*args],env=env,capture_output=True,text=True,stdin=subprocess.DEVNULL)
    ok=log==want and p.returncode==code and text in p.stdout+p.stderr
    print("ok  " if ok else "FAIL",name,"" if ok else (log[:],p.returncode,p.stdout,p.stderr))
K="/keypress/"
t("buttons",["up","up","ok"],[K+"Up",K+"Up",K+"Select"]); t("repeat",["volup*3"],[K+"VolumeUp"]*3)
t("bad button presses nothing",["up","banana"],[],1,"unknown"); t("open",["open","jelly"],["/launch/99"])
t("ambiguous",["open","net"],[],1,"which one"); t("type",["type","a b/é"],[K+"Lit_a",K+"Lit_%20",K+"Lit_b",K+"Lit_%2F",K+"Lit_%C3%A9"])
t("movie mode",["movie"],[K+"PowerOn","/launch/99"]); t("status",["status"],[],0,"showing: Netflix"); t("apps",["apps"],[],0,"Jellyfin")
t("outside address refused",["find","8.8.8.8"],[],1,"not a home"); deny=True; t("refusal explained",["home"],[K+"Home"],1,"Control by mobile apps"); deny=False
log.clear(); pid,fd=pty.fork()
if pid==0: os.execve(R,[R],env)
time.sleep(1)
for k in (b"\x1b[A",b"\r",b"\x7f",b"+",b"q"): os.write(fd,k); time.sleep(.3)
os.waitpid(pid,0); print("ok  " if log==[K+"Up",K+"Select",K+"Back",K+"VolumeUp"] else "FAIL","terminal remote",log)
