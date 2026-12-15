import os,re,json, subprocess, time, sys
from pathlib import Path
from live import connect, monitor_port
from reconnect import acquire_lock, heartbeat_lines, reconnect
root=Path(__file__).resolve().parent
js=r"""rows=>{
const k='__codexContextTokenInspectorPayload';
if(!window[k])return false;
if(!window.__remoteMonitor){
 const state=window.__remoteMonitor={payload:window[k]};
 state.merge=p=>{
   if(!p?.summaries)return;
   const keys=new Map();
   for(const row of document.querySelectorAll('[data-app-action-sidebar-thread-id]')){
     const id=row.getAttribute('data-app-action-sidebar-thread-id');
     for(const uuid of id.match(/[0-9a-f-]{36}/ig)||[])keys.set(uuid,id);
   }
   const local=p.summaries.filter(x=>!x.remote);
   const ids=new Set(local.map(x=>x.thread_id));
   p.summaries=local;
   if(Date.now()-state.at<9000)for(const x of state.rows){
     if(ids.has(x.thread_id))continue;
     const id=keys.get(x.thread_id);
     x.thread_keys=[x.thread_id,'local:'+x.thread_id,id].filter(Boolean);
     x.remote=true;
     local.push(x);
   }
 };
 Object.defineProperty(window,k,{configurable:true,get(){return state.payload},set(p){state.payload=p;state.merge(p)}});
}
const s=window.__remoteMonitor;
s.at=Date.now();if(rows)s.rows=rows;
s.merge(s.payload);
return s.rows.length;
}"""
import tempfile,threading
port = monitor_port()
try:
    lock = acquire_lock(root / f'.bridge-{port}.lock')
except OSError as exc:
    sys.exit(f'Cannot lock MonitorPlus sync for port {port}: {exc}')

def local():
    script=(root/'costs.js').read_text(encoding='utf-8')
    while True:
        try:
            c=connect()
            with subprocess.Popen([sys.executable,'-u',str(root/'session_stats.py')],stdout=subprocess.PIPE) as proc:
                try:
                    for line in proc.stdout:
                        rows=json.loads(line)
                        if rows is not None:last=rows
                        c.evaluate('('+script+')('+json.dumps(last)+')')
                finally:proc.terminate()
        except Exception as e:
            print('Local stats:',type(e).__name__,flush=True)
            time.sleep(4)
host=os.getenv('MONITOR_SSH_HOST','').strip()
if not host:
    local()
    sys.exit(0)
if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',host):
    sys.exit('MONITOR_SSH_HOST must be an SSH config alias')
threading.Thread(target=local,daemon=True).start()
def run():
    c=connect()
    try:
        with tempfile.TemporaryFile() as src:
            src.write((root/'pricing.py').read_bytes()+(root/'session_stats.py').read_bytes())
            src.seek(0)
            ssh=subprocess.Popen(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=6','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2',host,'python3 -u -'],stdin=src,stdout=subprocess.PIPE)
            try:
                last=None
                stream=heartbeat_lines(ssh)
                for line in stream:
                    rows=json.loads(line)
                    if rows is not None: last=rows
                    if last is None:continue
                    n=c.evaluate('('+js+')('+json.dumps(last)+')')
                    if rows is not None:print('Remote sessions:',n,flush=True)
            finally:
                stream.close()
                ssh.stdout.close()
    finally:c.close()
reconnect(run, connect, lambda: monitor_port() == port)
