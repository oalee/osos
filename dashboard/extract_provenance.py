import json,re,os,sys
# Session log of the coordinating AI (local, private); set OSOS_SESSION_LOG to its path.
src=os.environ['OSOS_SESSION_LOG']
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME=os.path.expanduser('~')
os.chdir(os.path.join(REPO,'provenance'))
for f in os.listdir('prompts'): os.remove('prompts/'+f)
seen={};order=[];tu2agent={}
for line in open(src):
    try: e=json.loads(line)
    except Exception: continue
    m=e.get('message') or {}
    if isinstance(m.get('content'),list):
        for c in m['content']:
            if c.get('type')=='tool_result':
                t=json.dumps(c.get('content'))
                mm=re.search(r'agentId: ([0-9a-f]+)',t)
                if mm: tu2agent[c.get('tool_use_id')]=mm.group(1)
seen={};order=[]
for line in open(src):
    try: e=json.loads(line)
    except Exception: continue
    m=e.get('message') or {}
    if m.get('role')!='assistant' or not isinstance(m.get('content'),list): continue
    for c in m['content']:
        if c.get('type')!='tool_use' or c.get('name') not in ('Agent','SendMessage'): continue
        i=c['input']; body=i.get('prompt') if c['name']=='Agent' else i.get('message','')
        k=(c['name'],body); ts=(e.get('timestamp') or '')[:19]
        if k in seen:
            if ts and not seen[k]['ts']: seen[k]['ts']=ts
            continue
        seen[k]={'ts':ts,'name':c['name'],'i':i,'body':body,'id':c.get('id')}; order.append(k)
words=[w.strip() for w in open(os.path.join(REPO,'.privacy-words.txt')) if w.strip()]
red=[(re.escape(REPO),'<repo>'),(re.escape(HOME),'<home>')]
# Extra redaction rules live in a private, git-ignored file (one "regex<TAB>replacement" per line),
# so this public script contains no identifying patterns.
for _l in open(os.path.join(REPO,'.privacy-redactions.tsv'),encoding='utf-8'):
    if _l.strip() and not _l.startswith('#'):
        _a,_b=_l.rstrip('\n').split('\t',1); red.append((_a,_b))
red+=[(re.escape(w),'[redacted]') for w in words if ':' not in w and not w.startswith('@')]
rows=[];n=0;fu={};agent2n={}
for k in order:
    s=seen[k];i=s['i']
    if s['name']=='Agent':
        n+=1; agent2n[tu2agent.get(s['id'])]=n; slug=re.sub(r'[^a-z0-9]+','-',i.get('description','').lower()).strip('-'); fn=f"prompts/{n:02d}-{slug}.md"; kind='task'; desc=i.get('description'); model=i.get('model') or 'inherit'
    else:
        t=agent2n.get(i.get('to'),n); fu[t]=fu.get(t,0)+1; fn=f"prompts/{t:02d}-followup-{fu[t]}.md"; kind='follow-up'; desc=i.get('summary'); model='(same worker)'
    body=s['body']
    for a,b in red: body=re.sub(a,b,body,flags=re.I)
    open(fn,'w').write(f"---\ntimestamp: {s['ts'] or 'unknown'}\nkind: {kind}\ndescription: {desc}\nworker_model: {model}\ncoordinator_model: claude-opus-5-5\nredactions: local paths; personal names and identifying words\n---\n\n{body}\n")
    rows.append((s['ts'] or 'unknown',kind,desc,model,fn))
with open('index.md','w') as f:
    f.write("# AI provenance log\n\nEvery instruction given to an AI worker while building OSOS, verbatim except for redactions (local paths, personal names). Coordinator model: claude-opus-5-5. Worker model `sonnet` = claude-sonnet-5-5. Human direction came from the project author in conversation; the coordinator turned it into these prompts.\n\n| Time (UTC) | Kind | Task | Worker model | Prompt |\n|---|---|---|---|---|\n")
    for r in rows: f.write(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | [{os.path.basename(r[4])}]({r[4]}) |\n")
print(len(rows))
for r in rows[12:]: print(r[0],r[1],r[2],r[4])

# ---- human direction (verbatim author instructions) and the initial plan ----
import csv as _csv, io as _io
msgs=[];plan=None
pat=re.compile(r'The user sent a new message while you were working:\s*\n(.*?)\n\nThis is how Claude Code surfaces',re.S)
for line in open(src):
    try: e=json.loads(line)
    except Exception: continue
    if e.get('type')=='queue-operation' and e.get('reason')=='absorbed_mid_turn' and isinstance(e.get('content'),str) and not e['content'].lstrip().startswith(('<','[')) and 'Another Claude session' not in e['content'] and 'agent-message' not in e['content']:
        msgs.append(((e.get('timestamp') or '')[:19],e['content'].strip())); continue   # typed while the assistant was working
    m=e.get('message') or {}; ts=(e.get('timestamp') or '')[:19]
    c=m.get('content')
    if m.get('role')=='user' and e.get('type')=='user' and not e.get('isMeta') and not e.get('isCompactSummary'):
        texts=[c] if isinstance(c,str) else [x.get('text','') for x in (c or []) if isinstance(x,dict) and x.get('type')=='text']
        for t in texts:
            t=re.sub(r'<system-reminder>.*?</system-reminder>','',t,flags=re.S)
            t=re.sub(r'\[[^\]]*usage[^\]]*\]','',t,flags=re.I)
            t=re.sub(r'Your claude\.ai usage limit has reset\..*','',t,flags=re.S).strip()
            if t and not t.startswith('<') and 'Another Claude session sent a message' not in t and 'This session is being continued' not in t:
                msgs.append((ts,t))
    if isinstance(c,list):
        for x in c:
            if isinstance(x,dict) and x.get('type')=='tool_result':
                for mm in pat.finditer(json.dumps(x.get('content'))):
                    msgs.append((ts,json.loads('"'+mm.group(1)+'"')))
    if plan is None and m.get('role')=='assistant' and isinstance(c,list):
        for x in c:
            if x.get('type')=='tool_use' and 'plan.csv' in json.dumps(x.get('input')) and '("d1"' in x['input'].get('command',''):
                plan=(ts,x['input']['command'])
seenm=set();out=[]
for ts,t in sorted(msgs,key=lambda x:x[0]):
    if t in seenm: continue
    seenm.add(t)
    for a,b in red: t=re.sub(a,b,t,flags=re.I)
    out.append((ts,t))
with open('direction.md','w') as f:
    f.write("# Human direction log\n\nEvery instruction the project author gave to the AI coordinator while building OSOS, verbatim and in order (typos kept), except redactions of personal names and private links. Messages from the earlier planning conversations on claude.ai, before this build session, are summarised in [initial-plan.md](initial-plan.md).\n\n")
    for ts,t in out: f.write(f"**{ts or 'time unknown'}**\n\n> "+t.replace('\n','\n> ')+"\n\n")
rows=re.findall(r'\("(\w+)","([^"]*)","([^"]*)","([^"]*)","([^"]*)"\)',plan[1]) if plan else []
with open('initial-plan.md','w') as f:
    f.write(f"""# Initial plan

This is where OSOS started, kept unchanged so anyone can compare the plan with what actually happened.

## Before the build: the idea

The idea began in earlier private planning conversations as "Openroot" (a civic-tech idea bank and transparent organisation). On 2026-12-09 the author reframed it as a neutral **Open Source Open Science (OSOS)** platform built from existing tools, with the platform itself as project #0. The resulting design document is [osos-project-0.md](../osos-project-0.md) (version 0.1); its "MVP and test plan" section is the original plan. The earlier private planning documents are not published because they contain personal details; the author's instructions from the build session are in [direction.md](direction.md).

## The first plan (as first written, {plan[0] if plan else 'unknown'} UTC)

| Step | Phase | What | Status then | Note then |
|---|---|---|---|---|
""")
    for r in rows: f.write("| "+" | ".join(x.replace('|','/') for x in r)+" |\n")
    f.write("\nThe current plan and its progress are kept in the local dashboard and summarised in the OSOS process log.\n")
s=open('index.md').read()
if 'initial-plan.md' not in s:
    s=s.replace("\n\n| Time","\n\nSee also: [the initial plan](initial-plan.md) and [the author's instructions, verbatim](direction.md).\n\n| Time",1)
    open('index.md','w').write(s)
print('direction msgs',len(out),'plan rows',len(rows))
