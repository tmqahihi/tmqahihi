"""Local cyberdeck drawings for tmqahihi. SVGs need no fonts or images from a CDN."""
from __future__ import annotations
import math
from datetime import date, timedelta
from html import escape

BG='#050910'
PANEL='#0a121e'
LINE='#213141'
WHITE='#e4f0fb'
MUTED='#9badbd'
CYAN='#3cdae7'
MINT='#51e6b5'
ROSE='#ff658f'
AMBER='#edbb73'
VIOLET='#ad9afa'
MONO="ui-monospace,Consolas,'Liberation Mono',monospace"
SANS="Inter,'Segoe UI',Arial,sans-serif"
ACCENTS=(CYAN,MINT,VIOLET,ROSE,AMBER,'#79bfff')


def text(x,y,value,size=14,color=WHITE,weight=400,tracking=0,anchor='start',font=MONO):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'letter-spacing="{tracking}" text-anchor="{anchor}" fill="{color}">{escape(str(value))}</text>')


def rect(x,y,w,h,fill='none',stroke='none',r=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'


def line(x1,y1,x2,y2,color=LINE,extra=''):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" {extra}/>'


def circle(x,y,r,fill='none',stroke='none',extra=''):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'


def path(d,stroke,fill='none',extra=''):
    return f'<path d="{d}" stroke="{stroke}" fill="{fill}" stroke-linejoin="round" {extra}/>'


def doc(w,h,title,desc,body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">\n'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>\n'
            '<defs><linearGradient id="bg" x2=".98" y2="1"><stop stop-color="#071720"/><stop offset=".46" stop-color="#070d17"/><stop offset="1" stop-color="#160d1c"/></linearGradient>'
            '<linearGradient id="rim"><stop stop-color="#179caa"/><stop offset=".48" stop-color="#253744"/><stop offset="1" stop-color="#9c4466"/></linearGradient>'
            '<linearGradient id="silver" x2=".8" y2=".8"><stop stop-color="#f4ffff"/><stop offset=".56" stop-color="#dae5f2"/><stop offset="1" stop-color="#83a8c3"/></linearGradient>'
            '<radialGradient id="aura"><stop stop-color="#19cfb5" stop-opacity=".52"/><stop offset=".38" stop-color="#0d8f89" stop-opacity=".35"/><stop offset="1" stop-color="#0a4245" stop-opacity="0"/></radialGradient>'
            '<pattern id="mesh" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#192d35" stroke-width=".45"/><circle cx="1" cy="1" r=".7" fill="#294447"/></pattern>'
            '<style>.cursor{animation:slide 17s ease-in-out infinite alternate}@keyframes slide{to{transform:translateX(var(--travel))}}.sweep{animation:spin 11s linear infinite}.orbit{animation:spin 39s linear infinite reverse}.beacon{animation:pulse 2.8s ease-in-out infinite}.wave{animation:wave 6s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}@keyframes pulse{50%{opacity:.3}}@keyframes wave{to{stroke-dashoffset:-96}}@media(prefers-reduced-motion:reduce){.sweep,.orbit,.beacon,.wave,.cursor{animation:none}}</style></defs>\n'
            +rect(1,1,w-2,h-2,'url(#bg)','url(#rim)',15)+rect(7,7,w-14,h-14,'none','#14232d',11)+'\n'
            +'\n'.join(body)+'\n</svg>\n')


def tag(x,y,value,color,small=False):
    fs=12 if small else 13;w=round(len(value)*fs*.62+18)
    return rect(x,y,w,25,'#0c1620',color,5,'stroke-opacity=".39"')+text(x+w/2,y+17,value,fs,WHITE,500,0,'middle'),w


def radar(cx,cy,k):
    shapes=[circle(0,0,173,'url(#aura)'),circle(0,0,133,'none','#314651'),circle(0,0,121,'none','#34616b','stroke-dasharray="3 6"')]
    for deg in range(0,360,5):
        a=math.radians(deg);r=132 if deg%30==0 else 138
        shapes.append(line(round(r*math.cos(a),2),round(r*math.sin(a),2),round(142*math.cos(a),2),round(142*math.sin(a),2),CYAN if deg%30==0 else '#48646e'))
    for r in [37,61,90]:shapes.append(circle(0,0,r,'none','#35646b','stroke-dasharray="2 4"'))
    shapes+= [line(-146,0,146,0,'#29454d'),line(0,-147,0,147,'#29454d'),
              '<g class="sweep">'+path('M0 0L0 -116A116 116 0 0 1 80 -84Z','none',CYAN,'opacity=".11"')+line(0,0,80,-84,CYAN,'opacity=".65"')+'</g>']
    # Isometric shield at the center of the scanner.
    shapes+=[circle(0,0,48,'#081a23',CYAN),circle(0,0,41,'none','#286369'),
             path('M0 -25L22 -16V2Q17 16 0 25Q-17 16 -22 2V-16Z',MINT,'#103a3b','stroke-width="1.6"'),
             path('M-10 0L-2 9L14 -9',MINT,'none','stroke-width="3"')]
    for a,r,caption,color in [(-123,117,'API',CYAN),(-23,92,'TCP',ROSE),(113,108,'LOG',MINT)]:
        t=math.radians(a);x=r*math.cos(t);y=r*math.sin(t)
        shapes += [circle(x,y,7,color,'none','opacity=".13" class="beacon"'),circle(x,y,2.8,color),text(round(x+7,1),round(y-6,1),caption,9,color,600)]
    shapes.append('<g class="orbit">'+circle(0,0,137,'none',CYAN,'stroke-dasharray="18 843" stroke-width="2.5"')+'</g>')
    return f'<g transform="translate({cx} {cy}) scale({k})">'+''.join(shapes)+'</g>'


def wave_panel(x,y,w):
    a=[rect(x,y,w,53,'#070e18','#233b41',7),text(x+13,y+17,'SIGNAL MONITOR',10,CYAN,700,1),text(x+w-13,y+17,'ILLUSTRATION',9,MUTED,500,1,'end')]
    for j,(color,amplitude) in enumerate([(MINT,5.3),(CYAN,4.1),(ROSE,2.8)]):
        pts=[]
        for q in range(0,int(w)-24,4):
            yy=y+36+math.sin(q/(19+j*9)+2*j)*amplitude*(.5+.5*math.cos(q/96+j))
            pts.append(('M' if not pts else 'L')+f'{x+12+q:.1f} {yy:.1f}')
        a.append(path(' '.join(pts),color,'none','stroke-width="1.25"'))
    return ''.join(a)


def hero(config,mobile=False):
    w,h=(420,568) if mobile else (1000,538)
    x=23 if mobile else 40
    s=[rect(12,12,w-24,h-24,'url(#mesh)','none',9,'opacity=".52"'),
       circle(x+4,35,3.6,MINT),text(x+15,39,'SECURITY LAB',12,CYAN,700,1.4),
       text(w-x,39,'VIET NAM  /  UTC+7',11,MUTED,600,.6,'end'),line(x,57,w-x,57)]
    if mobile:
        s+=[radar(318,174,.59),text(x,103,'@'+config['username'],16,CYAN,700,1),
            text(x,147,config['display_name'].rsplit(' ',1)[0],37,'url(#silver)',700,.1),text(x,188,config['display_name'].rsplit(' ',1)[-1],37,'url(#silver)',700,.1),
            text(x,226,'Systems & security',17,WHITE,600,0,'start',SANS),line(x,249,w-x,249)]
        start,step=278,62
    else:
        s+=[radar(776,239,1.13),text(x,100,'@'+config['username'],15,CYAN,700,2),
            text(x-2,165,config['display_name'],58,'url(#silver)',700,-1.5),
            text(x,204,'SYSTEMS & APPLICATION SECURITY',17,WHITE,600,1.15),
            text(x,230,'Web applications, automation and network defense.',15,MUTED,400,0,'start',SANS)]
        start,step=276,50
    for i,(label,tags,color) in enumerate(config['rows']):
        y=start+step*i
        s+=[path(f'M{x} {y-5}l4 -4 4 4 -4 4Z','none',color),text(x+15,y,label,13 if mobile else 14,color,700,.55)]
        tx=x+1
        for tagname in tags:
            item,tw=tag(tx,y+9,tagname,color,True);s.append(item);tx+=tw+7
    wy=h-96
    s += [wave_panel(x,wy,w-2*x),text(x,h-20,'GITHUB  /  '+config['username'].upper(),10,MUTED,600,.8),text(w-x,h-20,'TMQ  ·  SYSTEMS LAB',10,CYAN,600,.8,'end')]
    return doc(w,h,config['display_name']+' · '+config['username'],'Systems, application security and full-stack engineering. Animated radar and three areas of focus.',s)


def telemetry(snap, featured_count, mobile=False):
    w,h=(420,234) if mobile else (1000,171);x=19 if mobile else 26
    s=[circle(x+2,27,3,CYAN),text(x+13,31,'GITHUB TELEMETRY',14,WHITE,700,1),text(w-x,31,snap['date'],11,MUTED,500,0,'end')]
    metrics=[('PUBLIC REPOS',snap['repos'],CYAN),('CONTRIBUTIONS / 12M',snap.get('contributions'),MINT),('FEATURED REPOS',featured_count,VIOLET),('FOLLOWERS',snap['followers'],ROSE)]
    cols=2 if mobile else 4;gap=10;cw=(w-2*x-(cols-1)*gap)/cols
    for i,(label,value,col) in enumerate(metrics):
        a=x+(i%cols)*(cw+gap);b=44+(i//cols)*64
        s.extend([rect(a,b,cw,57,'#0b1420','#1d3040',5),rect(a+1,b,cw-2,2,col),
                  text(a+11,b+19,label,10,MUTED,700,.4),text(a+11,b+45,'—' if value is None else value,23,WHITE,700)])
    langs=snap.get('languages') or {}
    total=sum(langs.values()); yy=177 if mobile else 114
    s.append(text(x,yy+9,'PRIMARY LANGUAGES',10,MUTED,600,.65))
    start=x+(0 if mobile else 140);bary=yy+(19 if mobile else 2);width=w-x-start
    if total:
        pos=start
        for (n,count),color in zip(langs.items(),[ROSE,VIOLET,CYAN,MINT,AMBER,'#8795a7']):
            sw=width*count/total;s.append(rect(pos,bary,sw,5,color));pos+=sw
        legend='  ·  '.join(f'{n} {v}' for n,v in langs.items())
        s.append(text(x,bary+22,legend,11 if mobile else 13,WHITE,500))
    return doc(w,h,'GitHub activity · '+snap['date'],'Public account snapshot. Language counts refer to the primary language of classified repositories.',s)


def featured(items,mobile=False):
    w=420 if mobile else 1000;cols=1 if mobile else 3;gap=12;x=18 if mobile else 25
    cw=(w-2*x-(cols-1)*gap)/cols;ch=104 if mobile else 117
    h=66+math.ceil(len(items)/cols)*(ch+gap)
    s=[circle(x+3,28,3.3,CYAN),text(x+14,32,'FEATURED REPOSITORIES',15,WHITE,700,.7),text(w-x,32,f'{len(items):02}  /  PROJECTS',11,MUTED,600,0,'end')]
    for i,r in enumerate(items):
        px=x+(i%cols)*(cw+gap);py=48+(i//cols)*(ch+gap);c=ACCENTS[i%len(ACCENTS)]
        s += [rect(px,py,cw,ch,'#0b1320','#253444',7),rect(px+1,py,cw-2,2,c),
              text(px+13,py+31,r['name'],19,WHITE,700,-.55),text(px+cw-13,py+28,'↗',16,c,600,0,'end',SANS),
              text(px+13,py+57,r['short'],14,'#c6d4df',400,0,'start',SANS),
              line(px+13,py+ch-32,px+cw-13,py+ch-32),circle(px+16,py+ch-15,3,c),
              text(px+27,py+ch-11,r['stack'],12,MUTED,500)]
    return doc(w,h,'Featured repositories','Six selected tmqahihi repositories, their purpose and technology stacks.',s)


def badge(record,i):
    n=record['name'];w=max(113,round(len(n)*7.6+40));c=ACCENTS[i%len(ACCENTS)]
    # The transparent margin gives all clickable badges a little separation.
    return doc(w,30,n,'Open '+n+' on GitHub.',[circle(14,15,3,c),text(23,19,n,12,WHITE,700)])


def calendar(snap,mobile=False):
    graph=snap['calendar'];end=date.fromisoformat(graph['end']);start=end-timedelta(days=364)
    start-=timedelta(days=(start.weekday()+1)%7)
    cols=(end-start).days//7+1
    w=420 if mobile else 1000;left=18 if mobile else 33;step=(w-2*left)/cols
    top=62 if mobile else 62;h=int(top+step*7+28)
    colors=['#14202e','#3a2844','#63345d','#9f4784','#f56dc5']
    s=[circle(left+2,27,3,MINT),text(left+13,31,'CONTRIBUTION GRAPH',13,WHITE,700,.75),text(w-left,31,graph['end'],11,MUTED,500,0,'end')]
    for i in range(cols):
        sunday=start+timedelta(days=7*i)
        if sunday.day<=7 and (not mobile or sunday.month%2):
            s.append(text(left+step*i,top-8,sunday.strftime('%b').upper(),9,MUTED,500))
        for j in range(7):
            d=sunday+timedelta(days=j)
            if d>end:continue
            level=graph['levels'].get(d.isoformat(),0)
            s.append(rect(round(left+step*i,2),round(top+step*j,2),round(step*.78,2),round(step*.78,2),colors[level],'none',min(2,step*.13)))
    # A moving cursor sits on its own track, leaving the contribution colors intact.
    travel=w-2*left-22
    y=h-17
    s.append(line(left,y,w-left,y,'#27313c','stroke-dasharray="2 5"'))
    s.append(f'<g transform="translate({left} {y})"><g class="cursor" style="--travel:{travel}px">'+
             rect(0,-2,5,4,'#245866','none',1)+rect(6,-2,6,4,'#378e99','none',1)+
             rect(13,-3,8,6,CYAN,'none',1)+'</g></g>')
    return doc(w,h,'Public GitHub contribution calendar','Activity levels from the public profile of tmqahihi. Dark cells represent no contributions.',s)
