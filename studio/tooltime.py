"""Where a pipeline run's clock went: model time, tool time by the slowest tool in each program, and harness time between steps.
usage: tooltime.py <label>"""
import json,glob,re,sqlite3,bisect,collections,sys
lab='/home/nick/Documents/ai-agent-test/labs/studio/'+(sys.argv[1] if len(sys.argv)>1 else 'moon-sweep')
RUN=json.load(open(lab+'/run.json'))['run']
db=sqlite3.connect('file:/home/nick/Documents/ai-agent-test/data/platform.db?mode=ro',uri=True)
jobs=db.execute("select created_at,started_at,finished_at,exec_seconds,status from jobs where game_id=? and queue='llm' and finished_at is not null order by finished_at",(RUN,)).fetchall()
fin=[j[2] for j in jobs]
recs=[]
for p in glob.glob(lab+'/turns/*.jsonl'):
    step=p.split('/')[-1][:-6]
    for l in open(p,errors='replace'):
        try: r=json.loads(l)
        except: continue
        code=''
        for m in r.get('added',[]):
            for tc in m.get('tool_calls') or []:
                try: code+=json.loads(tc['function']['arguments']).get('code','')
                except Exception: code+=tc['function'].get('arguments','')
        recs.append((r['at'],step,code))
recs.sort()
TOOLS=['generate_media','play','test','screenshot','mock','view_image','check_syntax','write_file','edit_file','read_file','list_files','compose_world','check_off']
tool=collections.Counter(); n=collections.Counter(); mx=collections.Counter(); calls=collections.Counter()
llm_wall=llm_exec=between=unmatched=0; prev=None; big=[]
for at,step,code in recs:
    i=bisect.bisect_right(fin,at)-1
    if i<0 or (prev is not None and fin[i]<=prev[0]):
        unmatched+=1; prev=(at,step); continue
    c,s,f,ex,st=jobs[i]
    t=at-f
    llm_wall+=f-c; llm_exec+=ex or 0
    if prev is not None and 0<c-prev[0]<7200: between+=c-prev[0] if prev[1]!=step else 0; 
    used=[x for x in TOOLS if re.search(r'\b'+x+r'\s*\(',code)]
    for x in used: calls[x]+=len(re.findall(r'\b'+x+r'\s*\(',code))
    key=used[0] if used else ('no tool call' if not code else 'python only')
    tool[key]+=t; n[key]+=1; mx[key]=max(mx[key],t)
    if t>120: big.append((round(t),step,key))
    prev=(at,step)
run=json.load(open(lab+'/run.json'))
tot=sum(tool.values())
print(f"turns matched {sum(n.values())}, unmatched {unmatched}; run clock {run['elapsed']/3600:.2f} h")
print(f"model: wall (queued->done) {llm_wall/3600:.2f} h, engine exec {llm_exec/3600:.2f} h")
print(f"tool execution total {tot/3600:.2f} h; harness between steps (check passes, commits) {between/3600:.2f} h")
print(f"{'slowest tool in the program':28} {'turns':>6} {'total min':>10} {'mean s':>7} {'max s':>6} {'calls':>6}")
for k,v in tool.most_common():
    print(f"{k:28} {n[k]:6d} {v/60:10.1f} {v/n[k]:7.1f} {mx[k]:6.0f} {calls.get(k,''):>6}")
print('turns over 120 s:',sorted(big,reverse=True)[:12])
