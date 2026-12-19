import json,re
from pathlib import Path
catalog=json.loads((Path(__file__).parent/'instagram/film-index.json').read_text(encoding='utf8'))
grades={
'Edit & Documentary':'eq=contrast=1.05:saturation=0.94',
'Painting & Illustration':'gblur=sigma=0.7,eq=saturation=1.25',
'Sketch & Board':'hue=s=0,eq=contrast=1.3:brightness=0.07',
'Traditional Crafts':'colorbalance=rm=0.06:bm=-0.05,eq=saturation=1.12',
'Print & Printmaking':'eq=contrast=1.22:saturation=0.7,noise=alls=4:allf=t',
'Graphic & Type':'eq=contrast=1.13:saturation=1.25',
'Line Diagrams':'colorbalance=bm=0.12:rm=-0.07,eq=saturation=0.65',
'Cartoons':'eq=contrast=1.13:saturation=1.4,unsharp=5:5:0.75',
'Games':'eq=saturation=1.18,unsharp=3:3:0.8',
'Film & Tape':'eq=saturation=0.69:contrast=1.1,noise=alls=7:allf=t',
'Screens & Interfaces':'eq=contrast=1.08:saturation=0.83,colorbalance=bm=0.05',
'Light & Lines':'eq=contrast=1.15:saturation=1.4,colorbalance=bm=0.08',
'3D & Miniature':'eq=saturation=1.14,unsharp=5:5:0.45',
'Instruments & Evidence':'eq=contrast=1.08:saturation=0.55,colorbalance=gm=0.02',
'Data & Maps':'eq=contrast=1.07:saturation=1.05,unsharp=3:3:0.4'}
def select(p):
    key=p.get('filmStyle','none')
    if key=='auto':
        text=' '.join(str(p.get(x) or '') for x in ['goal','scope','name','script','subs']).lower()
        terms=set(re.findall(r'[a-z]{4,}',text))
        def score(x):return len(terms.intersection(re.findall(r'[a-z]{4,}',(x['en']+' '+' '.join(x['uses'])).lower())))
        return max(catalog,key=score)
    return next((x for x in catalog if x['slug']==key),None)
def grade(p):
    style=select(p)
    if not style:return ''
    if style['slug'] in ('silent-film','newsreel'):return 'hue=s=0,noise=alls=6:allf=t,'
    return grades[style['cat_en']]+','
