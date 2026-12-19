"""Build review drafts locally. This module never publishes."""
import copy,igdesk,crew
def run(source,tmp,studio,progress):
    p=copy.deepcopy(source)
    p.update(automatic=True,platform='instagram',postShape='vertical',igQC=True,autoRender=False)
    if 'vertical' not in p['shapes']:p['shapes'].append('vertical')
    problems=[]
    ai=bool(p.get('useAI',True) and crew.setup()['ai'])
    if not ai:problems.append('Ollama disabled or unavailable. Used local checks and supplied text.')
    p['useAI']=ai
    try:result=crew.automate(p,tmp,studio,progress)
    except Exception as exc:
        problems.append('Crew pass incomplete: '+str(exc)[:180])
        p.update(useAI=False,autoOrder=False,trim=False)
        try:result=crew.automate(p,tmp,studio,progress)
        except Exception as err:
            if p.get('stale'):raise
            problems.append('Transcription skipped: '+str(err)[:160])
            p['transcribe']=False
            result=crew.automate(p,tmp,studio,progress)
        ai=ai and bool(crew.setup()['ai'])
    p=result
    problems.extend(row[0]+' needs review' for row in p.get('report',[]) if row[1].startswith('Incomplete response'))
    raw='\n'.join(str(p.get(k) or '') for k in ('goal','subs','script','copy')).strip()
    if not raw:problems.append('No speech or brief available. Add an idea in Brief.')
    if ai and raw:
        todo=['reel','caption','carousel','story','plan','repurpose']
    else:todo=[]
    todo+= [k for k in ['audit','viral','profile','comment','reply','dm'] if p.get('source_'+k) and (ai or k in ('audit','viral','profile'))]
    if p.get('copy') or 'caption' in todo:todo.append('human')
    old=p.get('autoDrafts',{});generated={}
    for i,key in enumerate(todo,1):
        field='result_'+key
        if p.get(field) and p[field]!=old.get(key):continue
        progress(f'Instagram {i}/{len(todo)} · {key}')
        try:
            txt=p.get('source_'+key) or (p.get('result_caption') or p.get('copy') if key=='human' else raw)
            mode='check' if key in ('profile','audit','viral','human') else 'draft'
            r=igdesk.run(dict(project=p,key=key,text=txt,mode=mode,checks=[x['id'] for x in igdesk.rubric if p.get('rubric_'+x['id'])]))
            p[field]=generated[key]=r['text'];p['report_'+key]=r['report']
        except Exception:
            problems.append(key+' · Model output incomplete. Review the fallback or retry the workflow.')
            script=(p.get('script') or p.get('goal') or p.get('subs') or '').strip()
            caption=(p.get('copy') or script).strip()
            alt={'reel':script,'caption':caption,'story':caption,'repurpose':script,'plan':'Day 1 · Review Reel\nDay 3 · Adapt the main points into slides\nDay 5 · Follow up on questions','carousel':script}
            if alt.get(key):
                p[field]=generated[key]=alt[key]
                p['report_'+key]='Fallback draft from existing project material. Check before using.' 
    if not source.get('copy') and p.get('result_caption'):p['copy']=p['result_caption']
    p.update(autoDrafts={**old,**generated},autoIssues=problems,autoRender=True,useAI=source.get('useAI',True))
    progress('Rendering and verifying the review version')
    v=studio.produce(p,tmp);p['versions'].insert(0,v);p['stage']='Review'
    return p
