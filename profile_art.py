"""Local SVG artwork for the tmqahihi profile. All coordinates are in view-box units."""
from __future__ import annotations
from html import escape
import math

INK = "#151620"
CREAM = "#f6f1e7"
LILAC = "#b6a6ff"
ORANGE = "#ff945c"
SANS = "Inter, Arial, 'DejaVu Sans', sans-serif"
MONO = "'IBM Plex Mono', Consolas, 'DejaVu Sans Mono', monospace"


def xy(points):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def text(x, y, value, size, color=INK, weight=400, mono=False, anchor="start", spacing=0):
    font = MONO if mono else SANS
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{spacing}">{escape(str(value))}</text>')


def polygon(points, fill, stroke="none", width=1):
    return f'<polygon points="{xy(points)}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>'


def path(points, color, width=1, extra=""):
    return f'<polyline points="{xy(points)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def circle(x, y, rad, fill, stroke="none", width=1):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{rad}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def rect(x, y, w, h, fill, radius=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>'


def document(w, h, title, desc, elements):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-labelledby="title desc"><title id="title">{escape(title)}</title>'
            f'<desc id="desc">{escape(desc)}</desc>\n'+"\n".join(elements)+"\n</svg>\n")


def monogram(x, y, scale, color):
    # Three interlocked terminal traces form a compact M with a Q-shaped exit.
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{color}" '
            'stroke-width="2.3" stroke-linejoin="miter"><path d="M1 18V3h5l6 9 6-9h5v15h-5V9l-6 9-6-9v9z"/>'
            '<path d="M17 16l6 6h4"/></g>')


def processor():
    """Exploded processor package. Copper leads, thermal fins and the die share one projection."""
    out=[]
    def pos(u,v,z=0):return ((u-v)*.93,(u+v)*.43-z)
    def ring(rad,z):return [pos(u,v,z) for u,v in [(-rad,-rad),(rad,-rad),(rad,rad),(-rad,rad)]]
    def line(points,color,width=1,extra=""):out.append(path([pos(*p) for p in points],color,width,extra))
    def plate(a,b,z0,z1,top,left,right,edge):
        u0,v0=a;u1,v1=b
        face=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
        for inds,fill in [([1,2],right),([2,3],left)]:
            p,q=(face[k] for k in inds)
            out.append(polygon([pos(*p,z1),pos(*q,z1),pos(*q,z0),pos(*p,z0)],fill,edge,.8))
        out.append(polygon([pos(*p,z1) for p in face],top,edge,.9))
    # Printed routes extend beyond the board in the plane of the supporting substrate.
    for j in range(8):
        k=-56+j*14
        for rot in [False,True]:
            pts=[(86,k,-8),(105+j*2,k,-8),(119+j*2,k-12,-8),(144+j*3,k-12,-8)]
            if rot:pts=[(v,u,z) for u,v,z in pts]
            line(pts,("#645e88" if j%3 else "#ad806d"),.8)
            x,y=pos(*pts[-1]);out.append(circle(x,y,1.7,"#242431","#8b7581",.8))
    for a in [-70,70]:
        for b in [-70,70]:
            x1,y1=pos(a,b,0); x2,y2=pos(a,b,99)
            out.append(path([(x1,y1),(x2,y2)],"#746a8f",.9,'stroke-dasharray="3 4"'))
    plate((-86,-86),(86,86),0,8,"#342f50","#302744","#28243d","#a596ce")
    for k in range(-69,73,8):
        plate((k,82),(k+3.8,91),2,7,"#f5ab80","#9f634e","#aa7159","#d08c68")
        plate((82,k),(91,k+3.8),2,7,"#efab80","#9f634e","#aa7159","#d08c68")
    for u,v in [(-73,-73),(73,-73),(73,73),(-73,73)]:
        x,y=pos(u,v,8);out.append(f'<ellipse cx="{x}" cy="{y}" rx="5.2" ry="2.6" fill="#171623" stroke="#ad97c5"/>')
    for k in range(-58,62,8):
        for mirror in [False,True]:
            ps=[(k,71,9),(k,64,9),(k*.77,54,9),(k*.77,46,9)]
            if mirror:ps=[(b,a,c) for a,b,c in ps]
            line(ps,"#8f77ae",.8)
    plate((-54,-54),(54,54),11,17,"#9a83c3","#675b89","#534b72","#c8b4eb")
    plate((-43,-43),(43,43),18,24,"#514168","#3a324c","#322a45","#b79ac9")
    # A patterned silicon tile is visible through the open gap.
    for u in range(-32,33,12):
        for v in range(-32,33,12):
            c=["#f39d7e","#aa8dc8","#d5a6d1"][((u+32)//12+2*((v+32)//12))%3]
            plate((u,v),(u+7.8,v+7.8),24,25,c,c,c,"#69567e")
    plate((-57,-57),(57,57),47,52,"#8b7aa7","#685979","#514562","#d2b5d4")
    for k in range(-50,54,7):line([(k,-46,53),(k,46,53)],"#c6a8c8",1)
    plate((-65,-65),(65,65),72,82,"#ad96cf","#77648d","#645273","#e7d0ef")
    for k in range(-58,60,8):
        plate((k,-58),(k+3,58),82,98,"#d4bde8","#9b82b5","#715c8e","#dfc9ed")
    # Raised ceramic manufacturer's inlay on the cooling fins.
    plate((-26,-20),(27,20),98,99,"#2b2938","#635671","#675777","#e0c3d8")
    out.append('<g transform="matrix(.93 .43 -.93 .43 0 -99)">'
               +text(0,4,"TMQ",15,CREAM,700,True,"middle",1)+'</g>')
    return '<g>'+''.join(out)+'</g>'


def hero(config, mobile=False):
    name=config["display_name"].strip().title();handle=config["username"]
    w,h=(464,475) if mobile else (1040,392)
    s=[rect(0,0,w,h,INK,18),
       '<defs><pattern id="points" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".9" fill="#807997" opacity=".42"/></pattern></defs>']
    if mobile:
        s+=[rect(190,145,250,245,'url(#points)'),monogram(24,24,.96,LILAC),text(60,41,'@'+handle,14,CREAM,600,True),
            text(24,120,name.rsplit(' ',1)[0],66,CREAM,700,spacing=-3),text(24,187,name.rsplit(' ',1)[-1]+'.',66,CREAM,700,spacing=-3),
            '<g transform="translate(291 314) scale(.72)">'+processor()+'</g>',
            path([(24,380),(440,380)],"#46434e"),text(24,416,'Hệ thống & bảo mật',24,CREAM,600),
            text(24,450,'VIỆT NAM  /  UTC+7',13,LILAC,600,True,spacing=1)]
    else:
        s+=[rect(535,22,479,346,'url(#points)'),
            monogram(42,26,1,LILAC),text(80,43,'@'+handle,15,CREAM,600,True),
            text(1000,43,"VIỆT NAM  /  UTC+7",13,"#c8bdcf",600,True,"end",1.1),
            text(39,161,name.rsplit(' ',1)[0],98,CREAM,700,spacing=-5),
            text(39,258,name.rsplit(' ',1)[-1]+'.',98,CREAM,700,spacing=-5),
            path([(44,298),(464,298)],"#514957"),
            text(44,345,'Hệ thống & bảo mật',27,CREAM,500),
            '<g transform="translate(775 248) scale(1.12)">'+processor()+'</g>']
    return document(w,h,name+' · '+handle,'Hồ sơ hệ thống và bảo mật. Minh họa các lớp tản nhiệt, đế chip và đường mạch.',s)


def mail_card(name):
    w,h=460,188
    a=[rect(0,0,w,h,'#f0e8d9',12),
       '<defs><pattern id="paper" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".55" fill="#7a665a" opacity=".27"/></pattern></defs>',
       rect(0,0,w,h,'url(#paper)',12)]
    # Outgoing packet envelope with a routed stamp and cancellation lines.
    env=['<path d="M5 13h134v84H5z" fill="#ad9c85" transform="translate(3 4)"/>',
         '<path d="M4 11h135v85H4z" fill="#fff7e5" stroke="#3b3533" stroke-width="2"/>',
         '<path d="m5 95 48-43m85 44L90 53" fill="none" stroke="#8f816e" stroke-width="1.5"/>',
         '<path d="m5 13 62 48q6 4 12-1l58-47" fill="#e8dcca" stroke="#433a37" stroke-width="1.6"/>',
         rect(15,72,34,3,"#7c695c"),rect(15,80,19,2,'#a5917b'),
         '<rect x="105" y="18" width="24" height="27" fill="#e58651" stroke="#524031" stroke-width="1.7" stroke-dasharray="2 2"/>',
         '<path d="m111 31 5 5 8-12" stroke="#5d382d" fill="none" stroke-width="2"/>']
    a+=['<g transform="translate(274 35) rotate(-12 68 48)">'+''.join(env)+'</g>']
    for j in range(4):
        a.append(f'<path d="M367 {92+5*j}q12 -7 25 0t25 0" fill="none" stroke="#897471" stroke-width="1.1"/>')
    a+= [text(23,33,'ELECTRON  /  GRAPH',13,'#65574a',700,True,spacing=1),
         text(21,103,name,39,'#2d2927',700,spacing=-1.6),text(23,147,'Hộp thư Outlook',18,'#463c35',500),
         path([(419,159),(432,146),(422,146)],'#463c35',2),path([(432,146),(432,156)],'#463c35',2)]
    return document(w,h,name,'Trình đọc hộp thư Outlook. Hình chiếc phong bì có dấu định tuyến.',a)


def animal_card(name):
    w,h=460,188
    a=[rect(0,0,w,h,'#c4b6ec',12)]
    for x in range(268,442,12):
        for y in range(23,143,12):
            a.append(circle(x,y,.8,'#9b87c4'))
    # A low-poly feline head within the four corners of a classifier target.
    pts=[(299,32),(327,49),(361,48),(390,30),(384,77),(371,99),(347,122),(322,103),(304,80)]
    a.append(polygon(pts,'#736393','#382e4d',1.7))
    for points,col in [
        ([(299,32),(318,61),(327,49)],'#544766'), ([(390,30),(361,48),(373,63)],'#e2bc9f'),
        ([(318,61),(327,49),(361,48),(373,63),(347,73)],'#e1cfe5'),
        ([(304,80),(318,61),(347,73),(329,91)],'#ad92bb'), ([(384,77),(373,63),(347,73),(365,92)],'#8d76a2'),
        ([(329,91),(347,73),(365,92),(347,106)],'#e3c7c8'), ([(322,103),(329,91),(347,106),(347,122)],'#a28baa'),
        ([(371,99),(365,92),(347,106),(347,122)],'#665575')]:
        a.append(polygon(points,col,'#4e415f',.85))
    for x,y,sx,sy in [(288,24,1,1),(399,24,-1,1),(288,127,1,-1),(399,127,-1,-1)]:
        a.append(path([(x+12*sx,y),(x,y),(x,y+12*sy)],'#5b4b76',1.5))
    a += [path([(316,77),(325,80),(331,77)],'#362a41',2),path([(361,77),(367,78),(376,73)],'#362a41',2),
          polygon([(342,93),(352,93),(347,99)],'#4f3f51'),
          text(23,33,'PYTHON  /  FLASK',13,'#4c405f',700,True,spacing=1),
          text(21,103,name,39,'#2d2539',700,spacing=-1.6),text(23,147,'Ứng dụng web AI',18,'#493c59',500),
          path([(419,159),(432,146),(422,146)],'#493c59',2),path([(432,146),(432,156)],'#493c59',2)]
    return document(w,h,name,'Ứng dụng web AI bằng Flask. Hình minh họa đầu mèo dựng từ các đa giác.',a)


def project_card(item):
    return document(460,188,item['name'],item['description_vi'],[rect(0,0,460,188,'#e8e1ed',12),
        text(24,39,item.get('language',''),16),text(24,104,item['name'],34,INK,700),text(24,155,item['description_vi'],15)])


def activity(stats, day):
    online=stats is not None
    data=[("REPO CÔNG KHAI",stats["public_repos"]),("SAO",stats["total_stars"]),("ĐÓNG GÓP / 12 THÁNG",stats["contributions_year"])] if online else []
    a=[rect(0,0,840,110,INK,12)]
    if online:
        for i,(label,v) in enumerate(data):
            x=21+i*235
            a+=[text(x,31,label,12,LILAC,600,True),text(x,78,'—' if v is None else v,35,CREAM,600)]
        a.append(text(818,91,day,13,'#b6acbf',400,True,'end'))
    else:
        a+=[text(25,45,'Hoạt động trên GitHub',25,CREAM,600),text(25,80,'Chờ lần đồng bộ đầu tiên từ GitHub Actions.',16,'#c2b7d2')]
    return document(840,110,'Thống kê GitHub', 'Dữ liệu công khai theo lần cập nhật gần nhất.' if online else 'Chưa có số liệu đồng bộ.',a)


def pending_snake():
    return document(840,58,'Lịch đóng góp','Lịch đóng góp sẽ xuất hiện sau lần chạy đầu của workflow snake.',
        [rect(0,0,840,58,'#22212d',10),text(22,36,'Lịch đóng góp sẽ xuất hiện sau lần chạy đầu tiên.',17,CREAM)])
