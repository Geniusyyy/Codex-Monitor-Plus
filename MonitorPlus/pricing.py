# USD / 1M standard text tokens: uncached input, cached input, output.
# https://developers.openai.com/api/docs/pricing/ and /api/docs/models/{model}
rates={'6.3-astra':(8,.4,40),'6.2-astra':(8,.4,40),'6.2-sol':(2,.1,10),
 '6.1-sol':(2,.1,10),'6.1-terra':(1,.05,5),'6-luna':(.1,.01,.5),
 '6-astra':(10,1,50),'6-sol':(2,.2,10),'5.6-sol':(5,.5,30),'5.6-luna':(.2,.02,1.2)}
def amount(model,usage):
    price=rates.get((model or '').replace('gpt-',''))
    if not price:return None
    i,c,o=usage
    if min(i,c,o)<0 or i<c:return None
    a,b,d=price
    return ((i*a-c*(a-b)+o*d)/1e6,c*(a-b)/1e6)
def usage(u):
    return tuple(u.get(k,0) for k in ('input_tokens','cached_input_tokens','output_tokens'))
def calculate(records):
    prev=(0,0,0)
    total=saved=turn=0
    partial=missing=False
    priced=False
    model=last_turn=None
    for stamp,m,tid,current,latest in sorted(records,key=lambda e:e[0]):
        if current==prev:continue
        if current[0]<prev[0] or current[2]<prev[2]:
            total=saved=turn=0
            partial=missing=priced=False
            prev=(0,0,0)
        if tid!=last_turn or not tid:
            turn=0
            missing=False
        model,last_turn=m,tid
        delta=tuple(a-b for a,b in zip(current,prev))
        prev=current
        cost=amount(m,delta)
        if cost is None:
            partial=missing=True
            continue
        priced=True
        total+=cost[0]
        saved+=cost[1]
        latest_cost=amount(m,latest)
        turn+=latest_cost[0] if latest_cost and delta!=latest else cost[0]
        if delta!=latest:partial=True
    return dict(model=model,usd=total if priced else None,saved=saved if priced else None,
                turn=turn if not missing and priced else None,partial=partial)
