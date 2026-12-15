rows=>{
const s=window.__monitorCosts ||= {};
s.local=Object.fromEntries(rows.map(x=>[x.thread_id,x]));
s.at=Date.now();
if(s.timer)clearInterval(s.timer);
function render(){
 const r=document.getElementById('codex-context-token-inspector-root');
 if(!r)return;
 let box=r.querySelector('[data-costs]');
 if(!box){
   box=document.createElement('div');box.dataset.costs='';box.className='cti-hud-body';
   box.style.cssText='border-top:1px solid #8885;padding-top:6px;white-space:pre-line;font-variant-numeric:tabular-nums';
   r.append(box);
 }
 const id=r.__ctiSelectedThreadId;
 const x=s.local[id]||window.__remoteMonitor?.rows?.find(v=>v.thread_id===id);
 const c=x?.cost;
 const money=v=>v==null?'—':'$'+v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:v<1?4:2});
 let t='';
 if(r.__ctiSessionTotalTokens!=null&&c&&Date.now()-s.at<12000){
   const hit=x.session_input_tokens?(100*x.session_cached_input_tokens/x.session_input_tokens).toFixed(2)+'%':'—';
   t=[(c.model||'未知模型')+' · 缓存命中 '+hit,
      'API 估算 · USD'+(c.partial?'（部分估算）':''),
      '本轮 '+money(c.turn)+'   会话 '+money(c.usd),
      '缓存节省 '+money(c.saved)].join('\n');
   box.title='标准文本价格估算，非订阅扣款。缺少单价的请求不计入，历史缺失时按首个已知模型估算。未计缓存写入、长上下文溢价和工具费用。';
 }
 if(box.textContent!==t)box.textContent=t;
 box.hidden=!t;
}
render();s.timer=setInterval(render,200);
}
