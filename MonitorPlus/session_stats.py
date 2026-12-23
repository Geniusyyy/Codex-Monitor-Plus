import json,time,re,os,sys
if "calculate" not in globals():from pricing import calculate,usage
from pathlib import Path

cache={}
last=None
while True:
    rows={}
    events={}
    history={}
    for p in (Path(os.getenv('CODEX_HOME') or Path.home()/'.codex')/'sessions').rglob('rollout-*.jsonl'):
        try:
            stat=p.stat()
            key=(stat.st_ino,stat.st_size,stat.st_mtime_ns)
            if p not in cache or cache[p][0]!=key:
                tid=model=turn=None
                records=[]
                times=set()
                data=None
                with p.open('rb') as f:
                    for line in f:
                        if not any(tag in line[:150] for tag in (b'"turn_context"',b'"session_meta"',b'"compacted"',b'"token_count"')): continue
                        try: row=json.loads(line)
                        except ValueError: continue
                        pl=row.get('payload') or {}
                        if row['type']=='session_meta': tid=pl.get('id')
                        elif row['type']=='turn_context':
                            model=pl.get('model')
                            turn=pl.get('turn_id')
                        elif row['type']=='compacted': times.add(row['timestamp'])
                        elif row['type']=='event_msg' and pl.get('type')=='token_count' and pl.get('info'):
                            info=pl['info']
                            if not info.get('total_token_usage'):continue
                            records.append((row['timestamp'],model,turn,usage(info['total_token_usage']),usage(info.get('last_token_usage') or {})))
                            data={'updated_at':row['timestamp'],'context_window':info.get('model_context_window')}
                            for prefix,name in [('session','total_token_usage'),('latest_turn','last_token_usage')]:
                                for field in ('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','total_tokens'):
                                    data[prefix+'_'+field.replace('reasoning_output','reasoning')]=(info.get(name) or {}).get(field,0)
                if data and re.fullmatch('[0-9a-f-]{36}',tid or ''):
                    # This script also runs standalone over SSH.
                    total = (info.get('last_token_usage') or {}).get('total_tokens')
                    window = data['context_window']
                    valid = type(total) is int and total >= 0 and type(window) is int and window > 0
                    n = min(total, window) if valid else None
                    data.update(thread_id=tid, latest_context_tokens=n,
                                latest_context_percent=round(100*n/window, 1) if valid else None)
                else: data=None
                cache[p]=(key,data,tid,times,records)
            _,d,tid,times,records=cache[p]
            history.setdefault(tid,[]).extend(records)
            events.setdefault(tid,set()).update(times)
            if d and d['updated_at']>rows.get(d['thread_id'],{}).get('updated_at',''): rows[d['thread_id']]=d
        except (OSError,KeyError,TypeError): continue
    rows={k:dict(v,compactions=len(events[k]),cost=calculate(history[k])) for k,v in rows.items()}
    print(json.dumps(list(rows.values()) if rows!=last else None),flush=True)
    last=rows
    if '--once' in sys.argv: break
    time.sleep(2)
