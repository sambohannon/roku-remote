# Tests the screensaver tool with made-up pictures and a pretend TV.
import atexit, builtins, http.server, threading, subprocess, os, tempfile, hashlib, re, zipfile, io, json, pathlib
bad=[]
def print(*a):
    builtins.print(*a, flush=True)
    if a[0]=="FAIL": bad.append(a)
atexit.register(lambda: bad and os._exit(1))
tmp=tempfile.TemporaryDirectory(); T=pathlib.Path(tmp.name); got={}; dev="true"; other=""; answer="Install Success"
md=lambda x: hashlib.md5(x.encode()).hexdigest()
class H(http.server.BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(s,*a): pass
    def out(s,b,c=200,h=()):
        s.send_response(c); [s.send_header(*x) for x in h]; s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def auth(s):
        d=dict(re.findall(r'(\w+)="?([^",]+)"?',s.headers.get("Authorization","")))
        if d.get("response") and d["response"]==md(":".join([md('rokudev:rokudev:p"w\\1'),d["nonce"],d["nc"],d["cnonce"],d["qop"],md(s.command+":"+s.path)])): return True
        s.out(b"no",401,[("WWW-Authenticate",'Digest realm="rokudev", nonce="abc", qop="auth"')])
    def do_POST(s):
        b=s.rfile.read(int(s.headers.get("Content-Length",0)))
        if s.auth(): got["body"]=b; s.out(answer.encode())
    def do_GET(s):
        if s.path=="/query/device-info": s.out(f"<device-info><developer-enabled>{dev}</developer-enabled></device-info>".encode())
        elif s.path=="/query/apps": s.out(f"<apps>{other}</apps>".encode())
        elif s.auth(): s.out(b"ok")
v=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=v.serve_forever,daemon=True).start()
env={**os.environ,"ROKU_TEST":f"127.0.0.1:{v.server_port}","ROKU_PHOTOS_TEST":str(T)}
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","roku")
def t(name,args,code=0,text="",extra=lambda:True):
    p=subprocess.run([R,"photos",*args],env=env,capture_output=True,text=True,stdin=subprocess.DEVNULL); o=p.stdout+p.stderr
    ok=p.returncode==code and text in o and extra(); print("ok  " if ok else "FAIL",name,"" if ok else (p.returncode,o[-600:]))
def mk(f,src): subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",src,"-frames:v","1",str(T/f)],check=True)
mk("wide.jpg","testsrc2=s=4000x2250"); mk("tall.png","mandelbrot=s=1200x2000"); (T/"tall.png").rename(T/"tall 100%d.png"); mk("noise.jpg","nullsrc=s=3000x2000,geq=random(1)*255:128:128")
(T/"notes.txt").write_text("x"); (T/"broken.jpg").write_text("not a picture")
# a made-up photo with a GPS-like comment and "turned on its side" mark
j=(T/"wide.jpg").read_bytes(); tiff=b"MM\0*\0\0\0\x08\0\x02\x01\x0f\0\x02\0\0\0\x0b\0\0\0\x26\x01\x12\0\x03\0\0\0\x01\0\x06\0\0\0\0\0\0SECRETCAM\0\0"
ex=b"Exif\0\0"+tiff; (T/"side.jpg").write_bytes(j[:2]+b"\xff\xe1"+(len(ex)+2).to_bytes(2,"big")+ex+j[2:])
t("empty",[],0,"0 pictures"); t("send with none",["send"],1,"no pictures yet")
t("add, skipping non-pictures",["add",*[str(T/f) for f in ("wide.jpg","tall 100%d.png","noise.jpg","side.jpg","notes.txt")]],0,"added 4")
t("same name kept twice",["add",str(T/"wide.jpg")],0,"now 5"); t("remove",["remove","5"],0,"4 pictures",lambda:len(list((T/"photos/unused").iterdir()))==1)
t("bad number",["remove","9"],1,"give numbers"); t("set",["set","clock","24"],0,"saved"); t("bad setting",["set","clock","99"],1,"set seconds")
t("send before setup",["send"],1,"first: roku photos setup")
(T/"dev-password").write_text("wrong\n"); t("wrong password",["send"],1,"did not accept")
(T/"dev-password").write_text('p"w\\1\n'); t("send",["send"],0,"4 pictures sent")
b=got["body"]; z=zipfile.ZipFile(io.BytesIO(b[b.index(b"PK\x03\x04"):b.rindex(b"\r\n--")])); n=z.namelist()
print("ok  " if len([x for x in n if x.startswith("photos/")])==4 and "manifest" in n and len(b)<4e6 and json.loads(z.read("settings.json"))["clock"]=="24" else "FAIL","package contents",len(b),n)
print("ok  " if not any(b"SECRETCAM" in z.read(x) for x in n) and b"SECRETCAM" in (T/"side.jpg").read_bytes() else "FAIL","camera details removed")
import xml.dom.minidom; xml.dom.minidom.parseString(z.read("components/Saver.xml")); z.extractall(T/"out")
other='<app id="dev">Someone Else</app>'; t("does not replace another app",["send"],1,"--replace"); t("replace when told",["send","--replace"],0,"sent"); other=""
answer="<b>Install Failure: Compilation Failed.</b>"; t("TV's refusal is shown",["send"],1,"Compilation Failed"); answer="Install Success"
dev="false"; t("developer mode off explained",["send"],1,"Home Home Home"); dev="true"
t("broken file",["add",str(T/"broken.jpg")],0,"added 1"); t("broken file named",["send"],1,"cannot read broken.jpg")
