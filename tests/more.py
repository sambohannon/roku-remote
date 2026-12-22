# Tests volume, videos, sleep, JSON, watch and serve against a pretend Roku, pretend YouTube and pretend systemd.
import atexit, builtins, http.server, json, os, pathlib, re, signal, subprocess, tempfile, threading, time, urllib.error, urllib.request
bad=[]
def print(*a):
    builtins.print(*a, flush=True)
    if a[0]=="FAIL": bad.append(a)
atexit.register(lambda: bad and os._exit(1))
tmp=tempfile.TemporaryDirectory(); T=pathlib.Path(tmp.name); tv=dict(vol=10,app="Netflix",limited=False,old=False,stuck=False); log=[]; hooks=[]
def video(i,t): return '"videoRenderer":{"videoId":"%s","title":{"runs":[{"text":%s}]},"lengthText":{"accessibility":{"x":1},"simpleText":"3:0%s"},"ownerText":{"runs":[{"text":"Chan"}]}},'%(i*11,json.dumps(t),i)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def out(s,b,c=200): s.send_response(c); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        b=s.rfile.read(int(s.headers.get("Content-Length") or 0))
        if s.path=="/hook": hooks.append(json.loads(b)); return s.out(b"")
        log.append(s.path)
        if not tv["stuck"]: tv["vol"]=max(0,min(100,tv["vol"]+{"/keypress/VolumeUp":1,"/keypress/VolumeDown":-1}.get(s.path,0)))
        s.out(b"")
    def do_GET(s):
        if s.path=="/yt": return s.out(("x"+video("1",'One "quoted"')+video("2","Two")).encode())
        if tv["limited"] and s.path in ("/query/audio-device","/query/media-player","/query/apps"): return s.out(b"",403)
        if tv["old"] and s.path=="/query/audio-device": return s.out(b"",404)
        s.out({"/query/apps":'<apps><app id="12">Netflix</app></apps>',"/query/active-app":f'<active-app><app id="12">{tv["app"]}</app></active-app>',
          "/query/media-player":'<player error="false" state="play"><position>65000 ms</position><duration>3700000 ms</duration></player>',
          "/query/audio-device":f'<audio-device><global><muted>false</muted><volume>{tv["vol"]}</volume></global></audio-device>',
          "/query/device-info":f'<device-info><model-name>Fake</model-name><power-mode>PowerOn</power-mode><ecp-setting-mode>{"limited" if tv["limited"] else "enabled"}</ecp-setting-mode></device-info>'}[s.path].encode())
v=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=v.serve_forever,daemon=True).start(); at=f"127.0.0.1:{v.server_port}"
for n in ("systemd-run","systemctl"): (T/n).write_text(f'#!/bin/sh\necho {n} "$@" >> "{T}/sys"\ncase "$*" in *show*) [ -e "{T}/on" ] && printf "Description=TV off at 23:59\\nActiveState=active\\n";; esac\nexit 0\n'); (T/n).chmod(0o755)
env={**os.environ,"HOME":str(T),"PATH":f"{T}:{os.environ['PATH']}","ROKU_TEST":at,"ROKU_TEST_YOUTUBE":f"http://{at}/yt","PYTHONUNBUFFERED":"1"}
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","roku")
def go(*a): p=subprocess.run([R,*a],env=env,capture_output=True,text=True,stdin=subprocess.DEVNULL); return p.returncode,p.stdout,p.stdout+p.stderr
def ok(name,good,*why): print("ok  " if good else "FAIL",name,*(() if good else why))
def t(name,a,code,text,extra=lambda:True): log.clear(); c,_,o=go(*a); ok(name,c==code and text in o and extra(),c,o[-500:],log[-3:])
def j(*a): return json.loads(go("--json",*a)[1])
t("volume",["volume"],0,"10"); t("volume up to",["volume","15"],0,"volume 15",lambda:tv["vol"]==15 and len(log)==5); t("volume down to",["volume","3"],0,"volume 3",lambda:tv["vol"]==3)
t("volume already right",["volume","3"],0,"volume 3",lambda:not log); t("volume too high",["volume","101"],1,"0 to 100",lambda:not log)
tv["stuck"]=True; t("volume that will not move is reported",["volume","5"],1,"did not reach 5"); tv["stuck"]=False
tv["old"]=True; t("TV without volume",["volume","5"],1,"--from-zero",lambda:not log); t("volume from zero",["volume","5","--from-zero"],0,"volume 5",lambda:tv["vol"]==5); tv["old"]=False
s=j("status"); ok("status as JSON",s["position"]==65 and s["duration"]==3700 and s["volume"]==5 and s["app"]=="Netflix",s); t("status",["status"],0,"play: 0:01:05 of 1:01:40")
a=j("actions"); ok("actions",a["apps"]==["Netflix"] and "movie" in a["modes"] and "volup" in a["buttons"],a)
tv["limited"]=True; s=j("status"); a=j("actions"); e=j("volume"); ok("limited TV",s["volume"] is None and a["apps"]==[] and "Enabled" in a["apps_error"] and e["ok"] is False and "Enabled" in e["error"],s,a,e); tv["limited"]=False
w=j("videos","x"); ok("videos",[x["link"][-11:] for x in w]==["1"*11,"2"*11] and w[0]["title"]=='One "quoted"' and w[1]["length"]=="3:02" and w[1]["channel"]=="Chan",w)
t("youtube plays the first",["youtube","x"],0,"One",lambda:log==["/launch/837?contentId=11111111111&mediaType=video"])
t("youtube link",["youtube","https://www.youtube.com/watch?v=abcdefghijk"],0,"sent",lambda:log==["/launch/837?contentId=abcdefghijk&mediaType=video"])
t("sleep",["sleep","30"],0,"TV off at",lambda:"--on-active=30min" in (T/"sys").read_text() and "roku off" in (T/"sys").read_text()); t("no timer",["sleep"],0,"no timer")
(T/"on").touch(); t("timer shown",["sleep"],0,"23:59"); t("sleep off",["sleep","off"],0,"timer off"); t("bad sleep",["sleep","0"],1,"1 to 720")
(T/".config/roku/modes").write_text("quiet = volume 8, sleep 20\nwrong = up, volume 200\n"); t("mode with volume and sleep",["quiet"],0,"",lambda:tv["vol"]==8 and "20min" in (T/"sys").read_text()); t("bad mode presses nothing",["wrong"],1,"0 to 100",lambda:not log)
w=subprocess.Popen([R,"watch",f"http://{at}/hook"],env=env,stdout=subprocess.PIPE,text=True); time.sleep(1.2); tv["app"]="Jellyfin"; time.sleep(3); w.send_signal(signal.SIGINT); o=w.communicate(timeout=5)[0]
ok("watch and webhook",len(hooks)==1 and hooks[0]["event"]=="app" and hooks[0]["was"]=="Netflix" and hooks[0]["now"]=="Jellyfin" and json.loads(o)==hooks[0],hooks,o); t("bad webhook",["watch","file:///etc/passwd"],1,"http")
p=subprocess.Popen([R,"serve","0"],env=env,stdout=subprocess.PIPE,text=True); url=re.search(r"http://127\.0\.0\.1:\d+",p.stdout.readline())[0]; K=T/".config/roku/token"; key=K.read_text().strip()
def send(body,k=key):
    try: r=urllib.request.urlopen(urllib.request.Request(url,body.encode(),{"Authorization":"Bearer "+k}),timeout=20); return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code,json.loads(e.read())
ok("serve sets the volume",send('["volume","12"]')==(200,{"ok":True,"did":"volume 12"}) and tv["vol"]==12); log.clear()
ok("serve needs the token",send('["home"]',"wrong")[0]==401 and send('["home"]',"")[0]==401 and not log); ok("token is private",K.stat().st_mode&0o777==0o600)
ok("serve refuses the rest",all(send(b)[0]==400 for b in ('["serve"]','["watch","http://x"]','["photos","send"]','["find","10.0.0.1"]','["--json","find"]','[]','"home"','{"a":1}','nonsense','[1]')) and not log)
ok("serve reports a failure",send('["open","nothing"]')[0]==502); p.send_signal(signal.SIGINT); p.wait(5)
