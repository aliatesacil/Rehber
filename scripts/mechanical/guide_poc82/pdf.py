"""index.html -> PDF with headless Firefox over Marionette (WebDriver:Print)."""
import base64,json,socket,subprocess,sys,time
from pathlib import Path
src,out=Path(sys.argv[1]).resolve(),Path(sys.argv[2]);prof=Path(sys.argv[3]).resolve();prof.mkdir(exist_ok=True)
(prof/'user.js').write_text('user_pref("marionette.port",2899);user_pref("datareporting.policy.dataSubmissionEnabled",false);user_pref("toolkit.telemetry.enabled",false);')
p=subprocess.Popen(['firefox','--headless','--no-remote','--marionette','--profile',str(prof)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(80):
        try:s=socket.create_connection(('127.0.0.1',2899),2);break
        except OSError:time.sleep(.25)
    s.settimeout(240);buf=b''
    def rd():
        global buf
        while b':' not in buf:buf+=s.recv(65536)
        n,buf2=buf.split(b':',1);n=int(n)
        while len(buf2)<n:buf2+=s.recv(1<<20)
        buf=buf2[n:];return json.loads(buf2[:n])
    rd();mid=0
    def cmd(name,**a):
        global mid
        mid+=1;m=json.dumps([0,mid,name,a]).encode();s.sendall(str(len(m)).encode()+b':'+m);r=rd()
        if r[2]:raise SystemExit(r[2])
        return r[3]
    cmd('WebDriver:NewSession',capabilities={});cmd('WebDriver:Navigate',url=src.as_uri())
    cmd('WebDriver:ExecuteAsyncScript',script='const d=arguments[arguments.length-1];document.fonts.ready.then(()=>setTimeout(()=>d(document.fonts.size),4000));',args=[])
    print('fonts',cmd('WebDriver:ExecuteScript',script='return [...document.fonts].filter(f=>f.status=="loaded").map(f=>f.family+" "+f.weight)',args=[]))
    r=cmd('WebDriver:Print',page={'width':29.7,'height':21.0},margin={'top':.8,'bottom':.8,'left':.8,'right':.8},background=True,shrinkToFit=False,scale=1.0)
    out.write_bytes(base64.b64decode(r['value']));print(out,out.stat().st_size)
    try:cmd('Marionette:Quit',flags=['eForceQuit'])
    except Exception:pass
finally:
    time.sleep(1);p.terminate()
