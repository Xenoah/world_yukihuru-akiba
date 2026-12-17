"""r8 print plates. Run python tools/signage8.py with Inkscape 1.4 and Noto CJK.

All drawings, illustrations, patterns, shelf goods and type layouts are
generated here. No photographed packaging, ready-made artwork or logos.
Letterforms rasterized from Noto Sans CJK JP Bold / Noto Serif CJK JP Bold
(SIL Open Font License 1.1, https://github.com/notofonts/noto-cjk).
No font files are embedded. Coordinates within plates are in pixels, y down.
In the 'vacant' row, the two display slots and the first two hero and blade
slots provide mobile device / home appliance signs. The remaining slots
depict vacancies or renovations. 'floor' aliases the fourth blade.
"""
from contextlib import contextmanager
from math import cos, sin, pi
from pathlib import Path
from random import Random
import os
import subprocess
import tempfile

CATEGORIES = ('hobby','game','electronics','food','maid','discount','other','vacant')
COUNTS = dict(sign=2, display=2, blade=4, hero=3, floor=1)
DEST = Path(__file__).resolve().parents[1]/'Unity/Assets/Winter8/Textures/Front.png'


def bounds(category, kind, index):
    """Pixel rectangles at the top left. 'floor' is the fourth blade."""
    i = CATEGORIES.index(category) if isinstance(category,str) else category
    if not 0 <= i < 8 or not 0 <= index < COUNTS[kind]:
        raise ValueError((category,kind,index))
    return {'sign':(1024*index,512*i,1024,256),
            'display':(1024*index,512*i+256,1024,256),
            'blade':(2048+128*index,512*i,128,512),
            'floor':(2432,512*i,128,512),
            'hero':(2560+512*index,512*i,512,512)}[kind]


def uv(category, kind, index=0):
    """Return a six-pixel inset UV rectangle (left, bottom, right, top)."""
    x,y,w,h = bounds(category,kind,index)
    return (x+6)/4096,1-(y+h-6)/4096,(x+w-6)/4096,1-(y+6)/4096


# Generic product descriptions. None designate an establishment.
SIGNS = (
    (('トレカ買取','対戦席完備','新品・中古'), ('模型と玩具','塗料・工具','組立模型')),
    (('ゲームセンター','音楽ゲーム','景品入荷'), ('クレーンゲーム','ぬいぐるみ','新景品')),
    (('中古パソコン','動作確認済','買取受付'), ('電子部品','工具・配線','小分け販売')),
    (('中華そば','濃厚スープ','大盛無料'), ('炭火焼き','串焼・定食','お持ち帰り')),
    (('メイド喫茶','お食事と紅茶','お席あり'), ('手作りパフェ','季節の果実','数量限定')),
    (('日用品特価','まとめ買い','毎日お得'), ('在庫処分','雑貨・衣料','売り切り')),
    (('コミック・書籍','新刊と文庫','既刊入荷'), ('レコード買取','中古盤販売','試聴席')),
    (('入居者募集','店舗・事務所','内見受付'), ('改装工事中','安全第一','通行注意')),
)
BLADES = (
    ('中古買取','対戦席','模型販売', ('玩具','模型','対戦','買取')),
    ('音楽体験','景品入荷','対戦台', ('音楽','対戦','遊戯','景品')),
    ('部品販売','下取歓迎','修理受付', ('部品','修理','中古','新品')),
    ('つけ麺','夜定食','丼物', ('個室','宴会','定食','麺類')),
    ('喫茶室','甘味処','紅茶と菓子', ('個室','喫茶','喫茶','受付')),
    ('大特価','日用品','現品限り', ('衣料','雑貨','食品','特価')),
    ('古本市','新刊入荷','中古音盤', ('音盤','漫画','文芸','新刊')),
    ('中古携帯','総合家電','改装中', ('空室','空室','空室','改装')),
)
HEROES = (
    ('対戦会開催','新作模型','カプセル玩具'),
    ('協力プレイ','対戦受付中','景品入荷'),
    ('電子工作','試聴できます','中古特価'),
    ('濃厚つけ麺','大盛カレー','炭火串焼'),
    ('季節のパフェ','紅茶と焼菓子','メイド喫茶'),
    ('飲料特価','生活雑貨','まとめ買い'),
    ('新刊入荷','中古レコード','文庫フェア'),
    ('スマホ修理','総合家電','貸店舗'),
)
# deep shadow, saturated ground, key light, contrasting accent, paper
COLORS = (
    ('#220f43','#6a28af','#ff3777','#ffd650','#fffae3'),
    ('#10113a','#233fc1','#ff3461','#2af4e3','#fff5c5'),
    ('#08233f','#1357a2','#04c6d4','#ffc24b','#f5fffc'),
    ('#331423','#a21b26','#fc6622','#ffca61','#fff3ce'),
    ('#562046','#a13762','#ff81ab','#94e8df','#fff5e6'),
    ('#30204c','#c41528','#ffad20','#ffec4a','#fff7db'),
    ('#1e203d','#117674','#f95451','#ffca54','#ffefd1'),
    ('#222d42','#52607a','#88a3ab','#c8b185','#dfddd2'),
)
INK, CREAM, SUN, RED, ICE = '#201739','#fff8df','#ffc439','#fa344c','#58f4ee'
out = []


def paint(c, edge=None, sw=4):
    return 'fill="'+c+'"'+(f' stroke="{edge}" stroke-width="{sw}"' if edge else '')


def rect(x,y,w,h,c,r=0,e=None,t=4):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {paint(c,e,t)}/>')


def oval(x,y,a,b,c,e=None,t=4):
    out.append(f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" {paint(c,e,t)}/>')


def dot(x,y,r,c,e=None,t=4):
    oval(x,y,r,r,c,e,t)


def path(d,c,e=None,t=4):
    out.append(f'<path d="{d}" {paint(c,e,t)}/>')


def line(d,c,t=4):
    path(d,'none',c,t)


@contextmanager
def group(x=0,y=0,s=1,angle=0,sy=None,alpha=1):
    out.append(f'<g transform="translate({x},{y}) rotate({angle}) scale({s},{s if sy is None else sy})" opacity="{alpha}">')
    yield
    out.append('</g>')


def text(x,y,label,size,c,edge=None,width=0,serif=False,sx=1):
    # Two impressions keep counters open even with thick keylines.
    family = 'Noto Serif CJK JP' if serif else 'Noto Sans CJK JP'
    for ink,d in ([(edge,width*2)] if edge else []) + [(c,0)]:
        out.append(f'<text transform="translate({x},{y}) scale({sx},1)" y="{size*.368}" '
                   f'font-family="{family}" font-size="{size}" font-weight="700" text-anchor="middle" '
                   f'{paint(c,ink,d)}>{label}</text>')


def star(x,y,r,c,count=4,f=.28,angle=0,e=None,sw=3):
    pts = []
    for i in range(2*count):
        a = pi*i/count + angle - pi/2
        rad = r*(f if i%2 else 1.)
        pts.append(f'{x+rad*cos(a):.2f} {y+rad*sin(a):.2f}')
    path('M'+' L'.join(pts)+'Z',c,e,sw)


def heart(x,y,r,c,e=None):
    with group(x,y,r/20):
        path('M0 19 Q-28 -1 -18 -13 Q-10 -22 0 -11 Q10 -22 18 -13 Q28 -1 0 19Z',c,e,2)


def flare(x,y,a=1):
    star(x,y,25*a,CREAM)
    star(x+24*a,y-18*a,10*a,SUN)


def field(i,j,w,h):
    n,b,k,a,p = COLORS[i]
    rect(0,0,w,h,b)
    if i==7:
        for y in range(12,h,23):
            rect(0,y,w,4,n)
            rect(0,y+5,w,2,k)
        return
    rng=Random(i*33+j*7)
    if j%3==0:
        with group(w*.47,h*.39,alpha=.45):
            for r in range(20):
                with group(angle=18*r):
                    path(f'M0 0 L{w*1.4} -20 L{w*1.4} 145Z',k)
    elif j%3==1:
        for x in range(-h,w+256,146):
            with group(x,0,angle=29,alpha=.45):
                rect(0,-w,50,w*3,n)
                rect(57,-w,6,w*3,a)
    else:
        with group(alpha=.57):
            for r in range(62,w+90,42):
                dot(w*.5,h*.4,r,'none',k,r%24+2)
    with group(alpha=.32):
        for y in range(10,h,20):
            for x in range(w-116+(y%40)//2,w,20):
                dot(x,y,(x-w+145)/21,p)
    for _ in range(16):
        x,y = rng.randrange(w),rng.randrange(h)
        star(x,y,rng.randint(5,21),rng.choice((a,p)))


# Artwork uses an origin at the center of each motif. The same drawings
# also appear in miniature on the shelf fronts.
def dragon():
    # Indigo scales, double crescent horns and the incandescent throat.
    plum,amethyst,lilac = '#381d74','#8350cb','#c899fb'
    path('M-4 136 Q-118 130 -137 52 L-208 75 L-131 -48 L-181 -116 L-74 -97 L-16 -42Z',plum,INK,8)
    path('M-35 113 L-127 46 L-194 65 L-105 -35 L-162 -101 Q-59 -75 -35 113',amethyst)
    path('M-114 80 Q-138 152 -70 176 Q-170 156 -165 88 Q-166 49 -113 24',lilac,INK,6)
    path('M-44 151 C89 143 141 9 8 -21 L-86 -29 L-21 -124 L137 -87 L87 -63 L182 -39 L137 -13 L195 64 L154 60 L184 145 L104 114 L76 185Z',plum,INK,7)
    path('M28 -103 L116 -94 L76 -61 L154 -43 L103 -23 L159 41 L112 27 L158 118 L82 70 L77 129 L13 124Q95 63 28 -103',amethyst)
    path('M-73 -79 Q-141 -142 -100 -188 Q-98 -125 -14 -119 L-21 -73Z',SUN,INK,6)
    path('M-92 -80 L-62 -119 L-7 -138 L46 -100 L130 -125 L81 -44 L26 -15 L5 -17 L-51 25 L-116 21 L-169 -12 L-160 -47Z',amethyst,INK,7)
    path('M-157 -40 L-76 -74 L-36 -112 L22 -104 L-60 -42 L-111 -34 L-151 -13Z',lilac)
    path('M-75 -67 L0 -78 L-30 -43 L-64 -44Z',INK)
    path('M-63 -62 L-12 -72 L-31 -48 L-52 -48Z',SUN)
    oval(-42,-57,4,9,INK)
    dot(-45,-62,3,CREAM)
    path('M-145 -32 L-122 -33 L-136 -23Z',INK)
    path('M-118 17 L-27 -20 L-61 49 L-106 68Z',RED,INK,6)
    for x,y in [(-109,12),(-78,-1)]:
        path(f'M{x} {y}l20 -8 -13 28Z',CREAM,INK,3)
    path('M-21 -95 Q80 -118 92 -205 Q128 -112 -2 -64Z',SUN,INK,6)
    path('M4 -93 Q82 -129 90 -174 Q89 -115 4 -93',CREAM)
    path('M11 -45 L94 -106 L59 -50Z',lilac)
    path('M-4 36 Q-35 69 -84 63 L-23 176 L66 168 L78 93Z',SUN,INK,6)
    for i in range(3):
        line(f'M{-64+16*i} {87+26*i} q61 -3 103 -36','#c97045',5)
    path('M-102 57 Q-148 43 -191 119 L-153 100 L-196 171 L-130 148 L-136 188 Q-35 136 -102 57Z',RED,INK,5)
    path('M-110 72 Q-113 94 -164 136 L-125 124 L-129 156 Q-68 106 -110 72',SUN)
    star(-113,103,31,CREAM)


def card(x,y,scale,angle,j):
    with group(x,y,scale,angle):
        rect(-115,-165,230,330,INK,14,SUN,8)
        rect(-103,-153,206,306,'none',9,CREAM,2)
        dot(0,-24,89,('#4c33aa','#c9315b','#126c72')[j],SUN,4)
        star(0,-24,96,('#9663f1',RED,ICE)[j],8,.52,.19)
        star(0,-24,78,SUN,4,.31,0,INK,4)
        star(0,-24,45,CREAM,4,.44)
        for a in range(-2,3):
            star(a*30,97,12,SUN,5,.54)
        for v in (-1,1):
            star(v*85,v*132,14,SUN)
        line('M-76 122h152 M-56 133h112 M-52 -122h104',CREAM,4)


def robot():
    # Salvage automaton, single large lens, asymmetric cobalt plating.
    steel,blue,shadow='#95bfd5','#3474d9','#312b65'
    path('M-43 -18L-192 -95L-148 8L-204 110L-119 91L-96 145L158 147L134 -54L55 -99Z',shadow,INK,8)
    path('M-33 27L-178 -75L-142 1L-192 94L-110 52Z',blue,INK,6)
    path('M-166 -56L-60 9L-129 -17Z',ICE)
    path('M41 -43L91 -164L146 -171L127 -121L172 -111L97 -5Z',RED,INK,7)
    path('M95 -151L131 -158L94 -105Z',SUN)
    path('M-107 26 L-7 6 L93 42 L108 119 L13 182 L-104 140Z',blue,INK,8)
    path('M-112 33 L8 74 L96 29 L75 86 L14 123 L-90 83Z',CREAM,INK,6)
    path('M-52 59 L8 87 L55 53 L21 121Z',RED,INK,5)
    path('M-46 69L2 88L29 79L2 98Z',SUN)
    for i in range(3):
        line(f'M-75 {101+12*i}l47 15',INK,6)
    path('M-135 -62 L-84 -128 L-19 -144 L42 -107 L53 -52 L20 3 L-47 30 L-104 7Z',CREAM,INK,7)
    path('M-112 -79 L-46 -132 L-23 -132 L-69 -79Z',steel)
    path('M-127 -53L-5 -79L-16 -10L-100 -10Z',shadow,INK,6)
    dot(-72,-43,33,ICE,INK,6)
    dot(-72,-43,21,blue,CREAM,4)
    dot(-65,-51,10,CREAM)
    path('M-27 -96L-2 -153L44 -200L14 -123L51 -99L2 -58Z',RED,INK,6)
    path('M3 -52L24 -93L55 -94L57 -27L19 0L-1 -11Z',steel,INK,6)
    dot(27,-50,18,blue,INK,5)
    dot(27,-50,7,ICE)
    with group(119,24,1,-16):
        path('M-63 -56L0 -90L80 -54L87 72L34 121L-42 79Z',steel,INK,8)
        path('M-52 -39L27 -15L68 -39L68 61L29 89L-38 58Z',blue,INK,4)
        path('M-56 -58L-6 -79L62 -54L19 -33Z',CREAM)
        for j in range(3):
            line(f'M-23 {8+j*16}l60 13',ICE if j==0 else INK,7)
        for x,y in ((-38,-32),(52,-14),(12,60)):
            dot(x,y,4,CREAM,INK,2)
    star(-97,-57,32,CREAM)


def cub():
    # A flying russet sugar glider with a sea-green scarf.
    orange,shade='#ff9335','#ca443c'
    path('M20 57 Q54 174 133 77 Q238 -49 178 100 Q114 224 -6 131Z',orange,INK,7)
    path('M119 94 Q154 105 160 126 L138 144 Q131 121 95 113Z',shade)
    path('M-62 6L-145 -47Q-217 -52 -182 25Q-143 89 -106 97Q-89 190 -44 140 L12 149Q81 184 83 102 Q132 89 153 1Q160 -48 116 -27 L53 22Z',orange,INK,9)
    oval(-4,95,55,51,CREAM)
    path('M-103 -16Q-142 -161 -92 -140L-47 -106Q-11 -126 44 -97L112 -132Q133 -122 98 -39C124 66 -87 79 -103 -16Z',orange,INK,9)
    path('M-99 -81L-102 -117L-65 -91Z M53 -80L96 -111L86 -66Z',shade)
    path('M-90 -3Q-72 -50 -18 -11Q43 -54 90 -16 C94 45 -72 68 -90 -3Z',CREAM)
    for x,y in [(-60,-39),(34,-45)]:
        oval(x,y,10,17,INK)
        dot(x+3,y-8,4,CREAM)
        oval(x,y+25,13,6,'#ff9a92')
    path('M-37 -13Q-14 4 9 -14Q-11 53 -37 -13Z',RED,INK,4)
    oval(-16,-18,8,5,INK)
    path('M37 58Q148 103 206 52L188 88L210 109Q91 122 37 81Z',ICE,INK,7)
    path('M-81 32Q-11 51 81 23L74 52Q0 85 -79 61Z',ICE,INK,6)
    line('M-65 54Q-18 66 38 49',CREAM,4)
    for x in (-159,130):
        dot(x,1,12,shade)
    star(-3,-90,15,CREAM,4)


def capsule(x,y,r,c,angle):
    with group(x,y,r/50,angle):
        dot(0,0,48,'#cef8fc',INK,5)
        star(3,-6,29,c,5,.52)
        path('M-49 0Q0 14 49 0 C43 70 -44 59 -49 0Z',c,INK,5)
        line('M-32 -16Q-22 -34 -8 -35',CREAM,9)
        line('M18 29l10 -8',CREAM,5)


def capsules():
    rect(-108,-160,216,319,RED,29,INK,9)
    rect(-97,-142,194,160,'#bff7f5',34,INK,6)
    for j,(x,y) in enumerate([(-58,-88),(4,-94),(58,-85),(-60,-22),(0,-35),(55,-26)]):
        capsule(x,y,35,(SUN,ICE,RED)[j%3],j*34)
    rect(-89,35,178,104,CREAM,15,INK,6)
    dot(-33,86,36,RED,INK,5)
    with group(-33,86,1,-32):
        rect(-45,-9,90,18,SUN,7,INK,5)
    rect(23,63,49,51,INK,9)
    line('M-74 -128L-85 -112 M-50 -128L-82 -81',CREAM,7)
    capsule(124,102,66,'#3ca0e3',26)
    capsule(-144,15,58,'#a750d1',-38)
    capsule(147,-91,51,SUN,24)


def ship():
    # Winged racing vessel, bright contrails to read across the boulevard.
    with group(0,-25,1,31):
        for x in (-110,-77,0,77,110):
            path(f'M{x-17} 64l13 300 26 -300Z',ICE)
            path(f'M{x-13} 64l12 190 17 -190Z',CREAM)
        for s in (1,-1):
            with group(0,0,s,0,1):
                path('M14 -47L147 33L160 -11 L171 85L89 53L81 100L22 70Z','#2872c3',INK,8)
                path('M28 -15L137 36L74 37L67 72L27 44Z',CREAM)
                path('M45 45L71 70L95 69L110 147L62 93Z',RED,INK,5)
                path('M112 -35L136 -72L137 47L107 64Z',SUN,INK,5)
                rect(98,41,44,54,'#3551b6',7,INK,6)
                rect(102,76,36,15,ICE,3,INK,3)
                for y in (52,62):
                    line(f'M107 {y}h24',CREAM,3)
        path('M0 -185Q-62 -68 -45 40L-24 100L0 76L25 100L45 40Q62 -68 0 -185Z',CREAM,INK,8)
        path('M0 -178L0 73L20 88L37 40Q54 -54 0 -178Z','#91c3ed')
        path('M0 -131L-24 -55L1 0L26 -55Z','#137fc1',INK,6)
        path('M-1 -104L-15 -54L-4 -66Z',ICE)
        path('M-39 -21L0 9L37 -21L37 11L0 38L-37 14Z',RED,INK,4)
        path('M0 15L0 32L30 11Z','#ac223d')
        dot(0,57,12,ICE,INK,4)
        star(129,-64,32,CREAM)


def arcade():
    navy,blue='#333165','#6066bd'
    path('M-121 -174L74 -174L127 -125L101 -15L159 39L131 169L-80 169L-143 99L-166 34L-122 -69Z',navy,INK,8)
    path('M75 -165L121 -123L95 -17L147 39L126 151L78 90L53 -71Z',blue)
    rect(-136,-166,220,60,RED,7,INK,6)
    for i in range(3):
        star(-81+i*56,-136,21,SUN,5,.55,0,INK,3)
    path('M-113 -102L63 -102L73 8L-137 8Z',INK)
    path('M-105 -91L52 -91L62 -3L-123 -3Z','#165489')
    line('M-108 -35h27l14 -35 24 51 14 -26h21l25 -31 9 32h27',ICE,7)
    for x in (-84,21):
        star(x,-60,10,SUN)
    path('M-143 -1L75 -1L115 56L-156 56Z',CREAM,INK,6)
    path('M-156 56L115 56L104 91L-144 91Z',RED,INK,6)
    line('M-132 73h221',SUN,7)
    rect(-68,111,123,36,INK,4)
    line('M-47 129h26M13 129h26',ICE,7)
    oval(-86,26,31,11,INK)
    line('M-86 24L-91 -28',INK,15)
    line('M-86 24L-91 -28',CREAM,6)
    dot(-91,-28,25,RED,INK,5)
    dot(-98,-37,7,CREAM)
    for i in range(2):
        for j in range(3):
            oval(-34+j*42+i*11,17+i*20,16,8,(ICE,SUN,RED)[j],INK,4)
    with group(148,-96,1,10):
        path('M-20 47V-40L41 -57V15', 'none',CREAM,12)
        oval(-32,44,24,16,CREAM)
        oval(30,19,24,16,CREAM)
    star(-162,-133,25,ICE)


def chip():
    board = '#007777'
    with group(0,0,1,-12):
        rect(-142,-138,284,276,board,17,INK,8)
        for j in range(4):
            with group(angle=j*90):
                for k in range(7):
                    p = 17*k-60
                    d = f'M{p} -61v-22l{-18 if k<4 else 18} -17v-20'
                    line(d,'#18a797',6)
                    dot(p+(-18 if k<4 else 18),-121,5,SUN)
                    rect(p-5,-75,11,24,CREAM,2)
                dot(-117,-109,10,SUN,INK,3)
                dot(-117,-109,4,INK)
                for k in range(2):
                    rect(-125+22*k,-85,16,35,INK,2)
                    rect(-122+22*k,-79,10,22,'#bcb4bf')
        rect(-62,-62,124,124,'#373854',12,INK,5)
        rect(-49,-49,98,98,'none',9,'#8693a9',4)
        path('M11 -38L-30 11L-2 7L-11 38L31 -12L5 -8Z',SUN)
        dot(-43,43,5,CREAM)
        for j in (1,-1):
            with group(155*j,-19*j,1,45):
                path('M0 -95V-65 L-13 -50V37L0 50V114','none',INK,13)
                line('M0 -95V-65 L-13 -50V37L0 50V114',CREAM,5)
                rect(-30,-50,35,85,SUN,10,INK,5)
                for k,c in enumerate((RED,INK,board)):
                    rect(-30,-37+17*k,35,9,c)
    flare(-73,-123)
    flare(127,75,.9)


def headphones():
    with group(0,0,1,-15):
        line('M-98 70C-180 -207 180 -207 98 70',INK,56)
        line('M-98 70C-180 -207 180 -207 98 70','#208fa3',38)
        line('M-119 -63C-85 -168 74 -168 118 -72',ICE,16)
        line('M-117 -98Q-50 -174 2 -147',CREAM,6)
        for s in (-1,1):
            with group(s*115,67,s,10*s,1):
                rect(-50,-73,60,145,INK,29)
                rect(-35,-63,25,119,'#56517e',11)
                rect(-6,-89,53,132,SUN,19,INK,6)
                oval(27,-5,37,52,'#298ca3',INK,5)
                oval(27,-5,20,33,INK,ICE,4)
                line('M21 -20v30M33 -25v40',CREAM,4)
        line('M103 123Q92 194 5 144Q-36 117 -82 178',INK,13)
        line('M103 123Q92 194 5 144Q-36 117 -82 178',ICE,5)
    for i,v in enumerate((34,45,12,61,24,51,32)):
        line(f'M{(i-3)*13} {-v//2}v{v}',ICE if i%2 else SUN,7)


def laptop():
    with group(0,0,1,8):
        rect(-153,-130,306,201,'#bac9db',12,INK,7)
        rect(-140,-117,280,173,INK,6)
        rect(-133,-110,266,157,'#2176b7',4)
        path('M-133 2L-83 -82L-1 5L74 -73L133 -10V47H-133Z','#18b5bd')
        path('M-133 18L-60 -33L23 32L133 -19V47H-133Z',ICE)
        dot(57,-73,23,SUN)
        path('M-153 70H153L199 128L184 139H-183L-199 128Z','#96accc',INK,7)
        path('M-147 76H147L178 116H-178Z',CREAM)
        for j in range(3):
            for k in range(12):
                rect((k-5.5)*(23+j)-10,81+10*j,19+j,7,INK,1)
        line('M-39 121H39',INK,5)
        dot(167,127,3,ICE)
    flare(-138,-109,1.3)
    flare(112,80)


def bowl():
    rust,broth='#b3421b','#d9721d'
    for i in range(3):
        line(f'M{-116+68*i} -82q25 -20 6 -38t10 -42',CREAM,8)
    with group(0,33,1,-7):
        rect(-69,91,138,44,CREAM,13,INK,6)
        path('M-182 -37Q-148 122 0 119Q148 122 182 -37Z',RED,INK,7)
        path('M-157 21 Q-22 95 151 24 Q132 54 87 84 Q-90 108 -157 21Z',rust)
        line('M-161 14Q0 106 161 14',SUN,10)
        line('M-135 52Q0 122 135 52',SUN,5)
        oval(0,-35,183,83,CREAM,INK,7)
        oval(0,-30,164,62,broth,rust,4)
        for a in range(8):
            line(f'M{-140+a*30} {-10-a%3*5}q5 -49 22 -8t21 -8 t22 -1',SUN,6)
        for x in (-70,-20):
            with group(x,-86,1,-16):
                rect(-24,-48,48,93,'#194b4c',4,INK,4)
                line('M-10 -38v57M6 -33v52','#367564',5)
        for x,y in [(-104,-49),(-78,-28)]:
            oval(x,y,42,30,'#f7b972',rust,6)
            line(f'M{x-21} {y-12}q32 -20 39 8 t-27 11 t10 -13',rust,5)
        oval(77,-29,48,38,CREAM,rust,4)
        oval(84,-27,24,20,'#ff9120')
        oval(78,-33,12,6,SUN)
        for k in range(12):
            x,y = -29+23*(k%4)+9*cos(k),-31+14*(k//4)
            oval(x,y,9,6,'none','#3e9835' if k%2 else '#aad435',5)
    for k in range(4):
        line(f'M{17+10*k} -90q-21 13 -9 38 t-4 38',SUN,8)
    for k in (0,1):
        line(f'M-5 {-87-9*k}L183 {-130-36*k}',INK,14)
        line(f'M-5 {-87-9*k}L183 {-130-36*k}',CREAM,6)


def curry():
    with group(0,0,1,-16):
        oval(0,20,210,118,'#ffb965',INK,8)
        oval(0,9,203,114,CREAM,INK,6)
        oval(0,9,176,91,'#994022','#d56723',8)
        for j in range(13):
            x,y = -70+76*cos(j*.48),45*sin(j*.48)
            dot(x,y,30,'#fff5d2')
        oval(-73,-4,76,58,'#fff5d2')
        for j in range(30):
            x,y = -76+53*cos(j*2.19),56*sin(j*1.34)
            oval(x,y,7,3,'#ead6ad')
        for x,y in [(71,-37),(126,-9),(96,44),(54,5),(13,63)]:
            with group(x,y,1,x):
                rect(-16,-14,32,28,'#f88a24',5,'#713729',4)
                line('M-8 -7h13',SUN,4)
        with group(2,0,1,29):
            for i in range(5):
                rect((i-2)*25-12,-51+abs(i-2)**2*4,25,108-abs(i-2)**2*9,'#ed7c19',10,'#712a28',5)
                line(f'M{(i-2)*25-4} -21v43',SUN,7)
        with group(102,-94,1,25):
            line('M-34 -35H112',INK,25)
            line('M-34 -35H112','#b2bcc4',15)
            oval(-62,-35,45,29,'#cbdada',INK,5)
            line('M-90 -35q8 -18 28 -16',CREAM,7)


def skewers():
    for j in (-1,0,1):
        with group(94*j,0,1,21*j):
            line('M0 -125V185',INK,18)
            line('M0 -125V185',CREAM,8)
            for q in range(5):
                with group(0,58-46*q,1,17*cos(j*4+q)):
                    if (q+j)%3==0:
                        rect(-26,-20,52,40,'#abd562',8,INK,5)
                        line('M-16 -8h32M-20 4h39',CREAM,5)
                    else:
                        rect(-37,-25,74,49,'#d76121',17,INK,5)
                        line('M-25 -8q9 -14 27 -7',SUN,8)
                        line('M-14 11l15 -14M6 12l16 -17','#893328',6)
    for x,y in ((-162,46),(129,116),(-69,-121)):
        flare(x,y,.75)


def berry(x,y,s=1):
    with group(x,y,s):
        path('M0 30C-72 -27 30 -52 29 -12Q30 7 0 30Z',RED,'#782245',4)
        path('M-26 -27L-7 -29L4 -42L11 -24L29 -19L4 -13Z','#58ac67')
        for x,y in [(-9,-9),(7,-5),(-1,10)]:
            oval(x,y,2,4,CREAM)


def parfait():
    pink = '#f9709d'
    with group(0,8,1,9):
        path('M-60 163Q-60 128 -18 145L-12 91L12 91L18 145Q65 128 65 163Z',ICE,INK,5)
        path('M-106 -40C-94 84 -36 106 0 106S94 84 106 -40Z',CREAM,INK,6)
        path('M-93 -12Q-70 75 -13 84Q59 85 91 -12Z',pink)
        path('M-77 26Q5 68 79 26L72 42Q0 90 -72 42Z',CREAM)
        for x in range(-66,90,33):
            berry(x,5,.51)
        oval(0,-42,108,33,CREAM,INK,5)
        with group(67,-121,1,26):
            rect(-15,-72,30,148,SUN,7,INK,4)
            for y in range(-59,49,32):
                line(f'M-12 {y}l24 15','#9e5025',12)
        for x,y,c in [(-58,-71,pink),(34,-86,'#80dcc7'),(0,-123,CREAM)]:
            dot(x,y,49,c,INK,5)
            line(f'M{x-31} {y-9}q12 -29 34 -26',CREAM if c!=CREAM else SUN,7)
        for x,y in [(-73,-46),(44,-39),(-28,-52),(10,-164)]:
            berry(x,y)
        heart(102,-119,18,pink,CREAM)
    flare(-140,-102)
    flare(132,33)


def tea():
    pink,rose = '#ed7c98','#8a284c'
    oval(0,97,184,42,CREAM,INK,7)
    oval(0,96,160,26,'none',SUN,6)
    for i in range(3):
        line(f'M{-93+i*61} -75q-22 -20 5 -47 t-8 -54',CREAM,8)
    with group(-23,6,1,-6):
        oval(125,8,61,50,'none',INK,29)
        oval(125,8,61,50,'none',CREAM,18)
        path('M-136 -51Q-128 98 0 98Q128 98 136 -51Z',CREAM,INK,7)
        path('M-126 -15Q0 63 126 -15L117 17Q0 87 -117 17Z',pink)
        oval(0,-49,137,45,CREAM,INK,6)
        oval(0,-46,119,31,'#9c4827',SUN,5)
        heart(0,37,29,rose)
        line('M-75 -54Q-52 -65 -13 -63','#ed9978',7)
    for x,y in [(91,92),(147,78)]:
        dot(x,y,45,'#eeab50',INK,5)
        for j in range(7):
            dot(x+26*cos(j*2),y+24*sin(j*2),6,'#90452c')


def dress():
    # Lace bib, balloon sleeves and heart pockets on a tailor's display.
    with group(0,0,1,-6):
        path('M-94 -116Q-160 -99 -160 -31L-104 0L-91 -14L-68 31L-155 125Q0 185 155 125L68 31L91 -14L104 0L160 -31Q160 -99 94 -116Z','#2d2455',INK,7)
        for i in (-1,1):
            with group(0,0,i,0,1):
                line('M97 -99Q134 -73 125 -38','#726197',8)
                line('M-147 -28L-116 -9',CREAM,14)
                line('M78 83L94 120',INK,7)
        for i in range(-6,7):
            dot(i*20,151-i*i*.62,16,CREAM,INK,3)
        path('M-48 1Q-68 74 -127 123Q0 172 127 123Q68 74 48 1Z',CREAM,INK,5)
        path('M-84 -117L-58 14H58L84 -117Z',CREAM,INK,5)
        path('M-93 -131Q-52 -69 0 -99Q46 -69 93 -131Q63 -155 0 -150Q-63 -155 -93 -131Z',CREAM,INK,5)
        for j in (-1,1):
            heart(j*60,95,23,'#fd8baf')
            with group(0,-87,j,0,1):
                path('M0 0L51 -27V27Z',RED,INK,4)
                path('M4 9L35 53L11 42L2 54Z','#e74872',INK,4)
        dot(0,-87,14,SUN,INK,4)
        rect(-70,8,140,24,'#ff95af',7,INK,4)
        for y in (-42,-18):
            dot(0,y,6,INK)
    flare(-160,32)
    flare(108,-127)


def drinks():
    for i in (-1,1,0):
        with group(i*107,12-12*abs(i),1,18*i):
            col = (ICE,'#78cb51',SUN)[i+1]
            rect(-61,-124,122,242,col,23,INK,8)
            path('M-56 -32L56 -81V28L-56 66Z',CREAM)
            rect(-57,-132,114,18,'#bdd9d5',8,INK,5)
            rect(-57,105,114,18,'#bdd9d5',8,INK,5)
            line('M-41 -86V47',CREAM,8)
            dot(0,-4,36,col,INK,4)
            for a in range(0,360,60):
                with group(0,-4,angle=a):
                    line('M0 0V-33',CREAM,4)
            for x,y in ((37,53),(6,72),(33,80)):
                dot(x,y,7,'none',CREAM,4)
    flare(-131,-148)
    flare(138,74)


def supplies():
    with group(-60,-6,1,-12):
        path('M-83 129L-68 -76L-38 -105H33L75 -62L83 129Z',ICE,INK,8)
        rect(-45,-129,84,34,SUN,9,INK,5)
        path('M-69 -37H72L77 98Q-8 60 -75 95Z',CREAM)
        path('M0 -14Q-58 49 0 53Q59 49 0 -14Z','#2495c7')
        for x,y,r in ((-36,-50,12),(37,52,19),(61,-87,10)):
            dot(x,y,r,'none',CREAM,5)
    with group(92,2,1,11):
        rect(-48,-108,96,240,RED,21,INK,7)
        rect(-26,-132,52,30,SUN,6,INK,4)
        line('M0 -141V-160H69',INK,13)
        path('M-43 2L43 -51V42L-43 83Z',CREAM)
        star(0,18,33,SUN,5,.56,.18,INK)
        line('M-28 -70v48',CREAM,9)
    flare(-120,120)
    flare(103,-104)


def cart():
    with group(-18,8,1,-11):
        for x in (-69,130):
            dot(x,141,27,INK)
            dot(x,141,14,CREAM)
        for x,y,ang,c in [(-44,-82,-11,ICE),(36,-107,12,RED),(126,-90,25,SUN)]:
            with group(x,y,1,ang):
                rect(-44,-64,88,129,c,5,INK,7)
                rect(-43,-41,86,23,CREAM)
                line('M-24 2h43M-24 13h26',INK,5)
        path('M-109 -55H196L155 58H-68Z',CREAM,INK,8)
        line('M-196 -130H-138L-62 90H161',INK,24)
        line('M-196 -130H-138L-62 90H161','#82c5d3',10)
        line('M-191 -130h54',RED,16)
        for x in range(-73,188,32):
            line(f'M{x} -38l{(30-x)*.16} 79','#327eae',13)
        line('M-70 -15H164M-57 16H151','#327eae',9)
    flare(149,-115)


def books():
    with group(0,1,1,-12):
        for j in range(3):
            with group(9*(-1)**j,77-81*j,1,3*(-1)**j):
                c=(SUN,ICE,RED)[j]
                rect(-161,-35,327,78,c,13,INK,7)
                rect(-116,-26,274,58,CREAM,5,INK,4)
                for k in range(4):
                    line(f'M-97 {-14+11*k}h254','#d29268',4)
                line('M-140 -24V33',CREAM,7)
                path('M52 -16V66L83 49L104 66V-16Z',c,INK,4)
    for x,y in [(-169,-46),(133,-110),(170,31)]:
        star(x,y,24,CREAM)


def open_book():
    path('M-193 -78L0 -63L193 -78V137L0 156L-193 137Z',RED,INK,9)
    for sign in (1,-1):
        with group(0,0,sign,0,1):
            path('M0 -70Q89 -126 177 -99V114Q82 89 0 139Z',CREAM,INK,6)
            path('M12 -60Q87 -95 168 -88V-24Q80 -32 12 0Z',ICE,INK,4)
            star(108,-58,27,SUN,5,.6,.2,INK)
            for y in range(0,94,18):
                line(f'M29 {19+y}q53 -24 111 -16','#586279',6)
            line('M0 -55V126','#d7a581',5)
    path('M-89 -87Q-157 -117 -102 -164Q-36 -212 76 -163Q128 -122 66 -90L-13 -85L-47 -48L-43 -82Z',SUN,INK,6)
    for x in (-55,-17,21):
        dot(x,-128,9,INK)


def record():
    with group(0,0,1,12):
        rect(-171,-144,272,286,'#de6c53',4,INK,6)
        star(-60,-21,134,SUN,12,.52)
        dot(49,0,151,INK,CREAM,5)
        for j in range(64,146,12):
            dot(49,0,j,'none','#5d526a',2)
        path('M51 -2L143 -110Q172 -89 181 -62Z M47 5L-45 110Q-74 89 -80 62Z','#827598')
        dot(49,0,63,'#ff5364',INK,5)
        dot(49,0,43,'none',SUN,5)
        dot(49,0,13,CREAM,INK,4)
        path('M-169 -140H-61V139H-169Z',ICE,INK,6)
        for j in range(5):
            line(f'M-144 {-105+24*j}h58',INK,8)
        line('M-143 100h56M-143 117h39',CREAM,7)
    flare(153,-41)
    flare(-76,96,.74)


def letting(j):
    # Back-of-house diagrams and leasing ledgers for empty units.
    grey,light,paper = '#51637e','#99a8b2','#e0ddd1'
    rect(-177,-120,354,260,paper,0,INK,5)
    if j==1:
        for x in range(-170,168,46):
            path(f'M{x} 130l28 -30h17l-28 30Z',grey)
        path('M0 -91L105 73H-105Z','#dfac55',INK,7)
        line('M0 -41V18',INK,16)
        dot(0,45,9,INK)
    else:
        line('M-131 -80H126V90H24M-55 90H-131Z M-131 -6H-62V-80M74 -80V1H126',grey,7)
        line('M-42 88V28Q17 28 17 88 M-113 80V20H-75 M-75 21V66',light,3)
        for x in (13,36,59,82):
            rect(x+16,17,15,54,light)
        line('M-42 -43H48 M-42 -21H11',light,8)
        if j==2:
            with group(107,54,1,31):
                dot(0,0,51,'#e9c781',grey,5)
                dot(0,0,24,paper,grey,4)
                path('M-35 32H-167V71H-142V57H-121V71H-98V49H-19Z','#e9c781',grey,5)


def motif(i,j):
    if i==0 and j==0:
        card(-90,-18,.78,-23,0)
        card(92,-26,.82,24,1)
        with group(0,4,.85,-7):
            dragon()
    elif i==7:
        letting(j)
    else:
        ((None,robot,capsules),(ship,arcade,cub),(chip,headphones,laptop),
         (bowl,curry,skewers),(parfait,tea,dress),(drinks,supplies,cart),
         (books,record,open_book))[i][j]()


def scallop(x,y,w,edge,p,side=1):
    with group(x,y,1,0,side):
        for q in range(w//36+2):
            cx=q*36
            dot(cx,0,18,p,edge,2)
            dot(cx,5,6,edge)
        rect(-14,-26,w+30,26,p)


def backdrop(i,j):
    """Paper-specific motifs behind the collector, cafe and product posters."""
    n,b,k,a,p = COLORS[i]
    if i==2:
        rect(0,0,512,512,b)
        if j==0:
            for side in (1,-1):
                with group(256,256,side,0,1,alpha=.65):
                    for r in range(8):
                        start=-305+r*40
                        line(f'M-270 {start}h78l28 28h66',k,4)
                        dot(-98,start+28,7,p,k,3)
                    for q in range(5):
                        x=-32-q*37
                        line(f'M{x} -290v78l20 20v31',k,4)
                        dot(x+20,-160,6,k)
        elif j==1:
            for q in range(64):
                x=q*8
                y=110*sin(q*.109)**2+61*cos(q*.79)**2
                line(f'M{x} {280-y}v{2*y}',k,4)
        else:
            with group(256,256,1,34):
                for q in range(-7,8):
                    line(f'M{q*60} -420v840 M-420 {q*60}h840',k,2)
                for q in range(-5,6):
                    dot(q*60,q*60,6,p)
        for x,y in ((61,78),(453,383),(61,431),(448,57)):
            flare(x,y,.85)
    elif i==3:
        # Paper noren, seigaiha waves and charcoal fan strokes.
        rect(0,0,512,512,b if j!=2 else p)
        with group(alpha=.32):
            for y in range(-30,576,44):
                for x in range(-80,600,112):
                    for r in (52,40,28,16):
                        with group(x+(y+30)//44%2*56,y):
                            line(f'M{-r} 0A{r} {r} 0 0 1 {r} 0',a if j!=2 else k,3)
        dot(256,244,211,n if j!=2 else b,p if j!=2 else n,8)
        dot(256,244,201,'none',k,3)
    elif i==4:
        rect(0,0,512,512,b)
        for q in range(12):
            with group(0,q*44,alpha=.6):
                for x in range(12):
                    heart(44*x+(q%2)*22,15,11,k)
        oval(256,256,212,235,'#dd7191',p,26)
        oval(256,256,209,229,'none',b,5)
        for q in range(60):
            u=q*pi/30
            dot(256+214*cos(u),256+238*sin(u),4,'#d79194')
        if j!=2:
            for s in (-1,1):
                heart(256+173*s,138,25,k,p)
                star(256+149*s,367,28,p)
    else:
        field(i,j,512,512)
    if i==1 and j==0:
        # Two small incoming drones and a slashing engine trail.
        for x,y,t in ((87,132,11),(367,278,16)):
            with group(x,y,.44,t):
                path('M-105 -52L-42 -14L-12 -44L0 -26L18 -44L45 -14L106 -52L66 28L30 22L0 54L-30 22L-66 28Z',RED,INK,7)
                path('M-34 -7H34L0 25Z',SUN)
                line('M-31 -42L-31 -239 M48 -38V-173',CREAM,7)
        flare(107,234,1.2)
        flare(437,313,1.35)
    if i==1 and j==2:
        with group(257,315,1,-17):
            oval(0,0,242,134,'none',SUN,15)
            oval(0,0,255,150,'none',p,4)
    if i==0 and j==0:
        for x,y in ((85,64),(399,172),(63,238),(401,349)):
            flare(x,y)
    if i==0 and j==1:
        for x,y in ((38,353),(395,174)):
            line(f'M{x} {y}l72 -123',ICE,8)
            line(f'M{x+15} {y}l72 -123',p,3)


# Two additional electronics lines. The last strip keeps its shutter signs,
# directory and lease card. Its other slots are the six phone/appliance plates.
PHONE, TECH, NIGHT, PAPER = '#067b84','#244e77','#102645','#fbf7e9'


def smartphone():
    with group(-81,1,.79,-20):
        rect(-91,-177,182,354,SUN,24,INK,8)
        rect(-78,-166,156,331,'#ed8040',18,INK,4)
        rect(-65,-147,51,88,NIGHT,23)
        for y in (-122,-84):
            dot(-40,y,14,TECH,CREAM,3)
            dot(-35,y-4,5,ICE)
        dot(3,-124,6,CREAM)
        line('M-53 128H42',SUN,5)
    with group(41,-8,.97,10):
        rect(-102,-99,13,46,NIGHT,4)
        rect(92,-51,13,62,NIGHT,4)
        rect(-98,-178,196,356,'#bacadb',21,NIGHT,8)
        rect(-87,-167,174,334,NIGHT,17)
        rect(-77,-132,154,256,PHONE,4)
        path('M-77 -78Q-18 -118 77 -89V-132H-77Z','#169da5')
        path('M-77 29Q21 -61 77 1V124H-77Z','#149eac')
        path('M-77 73Q-24 26 77 47V124H-77Z','#3acdcf')
        dot(-36,-149,5,TECH)
        line('M-19 -149H22',PAPER,5)
        rect(-27,141,54,6,PAPER,3)
        for h in (21,48,73):
            line(f'M{-h*.72} {-30-h*.58}q{h*.72} {-h*.64} {h*1.44} 0',PAPER,10)
        dot(0,-25,6,PAPER)
        for j,c in enumerate((SUN,RED,TECH)):
            rect(-63+j*44,70,36,36,c,9,NIGHT,3)
            if j==0:
                star(-45,88,11,PAPER,5,.5)
            elif j==1:
                heart(-1,88,9,PAPER)
            else:
                dot(43,88,9,ICE)
        line('M-61 -98L-44 -116 M-61 -62L-12 -111',ICE,5)
    flare(135,-123)
    flare(-153,94)


def appliances():
    # Stereo towers, a high-contrast winter landscape and a front-load drum.
    for s in (-1,1):
        with group(184*s,2):
            rect(-40,-124,80,273,'#71909d',7,NIGHT,8)
            rect(-31,-117,62,258,NIGHT,3)
            for q in (-1,1):
                dot(0,7+86*q,25,TECH,'#b7d2d8',4)
                dot(0,7+86*q,12,NIGHT)
                dot(-3,6+86*q,5,PAPER)
    rect(-32,80,64,55,NIGHT)
    rect(-93,127,186,17,NIGHT,7)
    rect(-157,-138,314,228,PAPER,8,NIGHT,8)
    rect(-146,-127,292,197,'#4686b2',4,NIGHT,6)
    dot(79,-73,33,'#ffe498')
    path('M-143 6L-90 -62L-67 -46L-37 -89L55 6L106 -28L143 7V66H-143Z',TECH)
    path('M-73 -34L-37 -89L22 -28L-18 -46L-31 -30L-49 -51Z',PAPER)
    path('M-143 13Q-99 5 -63 19Q-25 34 -8 27Q75 1 143 11V66H-143Z',ICE)
    line('M-130 30h54 M-39 46H46 M65 30H105',PAPER,6)
    for x in (-22,-4,14):
        dot(x,79,4,NIGHT)
    with group(-118,84,.87):
        rect(-80,-99,160,198,'#bfd6dc',10,NIGHT,8)
        rect(-73,-90,146,42,PAPER,5)
        rect(-66,-82,42,22,TECH,4)
        dot(39,-71,12,SUN,INK,4)
        dot(0,21,60,PAPER,NIGHT,6)
        dot(0,21,44,TECH,NIGHT,5)
        path('M-41 17Q-12 5 14 22L41 18Q35 67 -1 61Q-42 54 -41 17Z','#3bc8d2')
        for x,y in ((-22,27),(15,41),(8,10)):
            dot(x,y,7,'none',PAPER,3)
    flare(114,-130)


def device_head(j):
    tint = TECH if j else PHONE
    rect(0,0,512,512,tint)
    for x in range(-5,12):
        line(f'M{x*51} 0l-262 518','#315e88' if j else '#128e96',24)
    if j==0:
        dot(263,212,199,'#65cfcd',PAPER,5)
        with group(258,217,1.03):
            smartphone()
        rect(0,402,512,110,NIGHT)
        line('M0 405H512',SUN,8)
        text(255,451,'スマホ修理',86,PAPER)
    else:
        rect(0,0,512,121,PAPER)
        line('M0 113H512',SUN,8)
        text(256,62,'総合家電',83,NIGHT,None,0,False,1.16)
        with group(256,294,1.02):
            appliances()
    rect(12,12,488,488,'none',4,NIGHT if j else PAPER,5)


def device_band(j):
    if j==0:
        rect(0,0,1024,256,PHONE)
        path('M0 0H278L215 256H0Z',NIGHT)
        path('M281 0H299L236 256H218Z',SUN)
        with group(126,130,.58):
            smartphone()
        text(639,93,'スマホ・携帯',131,PAPER,None,0,False,.909)
        rect(295,172,700,64,PAPER)
        rect(657,172,338,64,NIGHT)
        text(470,200,'スマホ修理',52,NIGHT)
        text(828,201,'下取・買取',52,SUN)
    else:
        rect(0,0,1024,256,PAPER)
        rect(0,0,1024,26,TECH)
        rect(0,230,1024,26,TECH)
        text(512,120,'家電・映像・音響',135,NIGHT,None,0,False,.869)
        for x in (16,995):
            rect(x,39,13,176,'#dda446')


def device_blade(j):
    bg,fg=(PAPER,TECH) if j else (PHONE,PAPER)
    rect(0,0,128,512,bg)
    rect(13,13,102,486,'none',4,fg,4)
    for q,c in enumerate(BLADES[7][j]):
        text(64,94+109*q,c,103,fg,None,0,False,.85)
    for y in (36,475):
        line(f'M31 {y}h66',SUN,6)


def hero(i,j):
    if i==7 and j<2:
        return device_head(j)
    n,b,k,a,p = COLORS[i]
    backdrop(i,j)
    title = HEROES[i][j]
    serif = i in (3,4,6)
    if j==0:
        with group(254,205,.895 if i==4 else 1.04):
            motif(i,j)
        if i==4:
            rect(0,395,512,117,b)
            scallop(0,393,512,b,p)
            text(256,453,title,71,p,n,3,True)
        elif i==3:
            rect(0,395,512,117,n)
            line('M28 401H484 M28 489H484',a,4)
            text(256,444,title,72,p,b,3,True)
        elif i==5:
            path('M-20 432L100 394L92 377L520 352V512H0Z',n)
            with group(256,440,1,-5):
                text(0,0,title,93,a,n,6,False,1.15)
        else:
            path('M-12 415L517 365V512H0Z',n)
            path('M0 416L512 366V380L0 430Z',a)
            with group(256,441,1,-5):
                text(0,0,title,73,p,n,2,serif,min(1.2,449/(len(title)*73)))
    elif j==1:
        if i not in (2,3,4,7):
            for r,c,w in [(229,n,16),(218,p,4)]:
                dot(254,255,r,'none',c,w)
        with group(254,312,.945):
            motif(i,j)
        if i==4:
            rect(0,0,512,115,n)
            scallop(0,125,512,b,p)
            text(256,57,title,65,p,None,0,True)
        elif i==3:
            rect(15,12,482,108,b)
            text(256,69,title,81,a,n,4,True)
        elif i==0:
            path('M26 29H490L488 107L447 136H27Z',n,ICE,4)
            text(254,79,title,79,a,None,0,False,1.18)
            for x in range(6):
                line(f'M{384+12*x} 131l7 -9',ICE,6)
        else:
            with group(259,76):
                rect(-232,-50,464,100,n,19,p,5)
                text(0,0,title,77,a if i!=7 else p,None,0,serif,min(1.12,428/(len(title)*77)))
        for x in (50,462):
            star(x,441,24,p)
    else:
        if i==4:
            rect(0,0,512,109,n)
            scallop(0,125,512,b,p)
            text(256,57,title,72,p,None,0,True)
        elif i==3:
            rect(0,0,512,119,n)
            text(256,63,title,77,p,b,4,True,1.21)
        else:
            path('M0 0H512V121L0 81Z',n)
            path('M0 81L512 121V142L0 98Z',k)
            with group(254,59,1,4):
                text(0,0,title,69,p,None,0,serif,min(1.24,452/(69*len(title))))
        with group(258,303,1.02):
            motif(i,j)
        if i in (0,1,5,6):
            star(72,431,57,a,9,.77,.11,n,5)
            text(72,431,'得' if i==5 else '新',66,n)
        if i==2:
            with group(76,431,1,-17):
                rect(-51,-51,102,102,a,13,n,4)
                text(0,0,'得',74,n)
        if i==3:
            with group(65,423,1,-4):
                rect(-42,-42,84,84,b,9,n,4)
                text(0,0,'焼',62,p,None,0,True)
    rect(12,12,488,488,'none',4,p if j==1 else n,6)


def sign(i,j):
    n,b,k,a,p = COLORS[i]
    title,left,right = SIGNS[i][j]
    serif = i in (3,4,6)
    if i==3:
        if j==0:
            rect(0,0,1024,256,p)
            for x in (0,855):
                rect(x,0,169,256,b)
            for x,t in ((83,left),(940,right)):
                for q,char in enumerate(t):
                    # Rotate the long-vowel stroke for vertical typesetting.
                    with group(x,19+(q+.5)*217/len(t),angle=90 if char=='ー' else 0):
                        text(0,0,char,206/len(t),p,None,0,True)
            line('M187 19H836M187 236H836',b,9)
            text(512,122,title,172,n,None,0,True,.89)
            with group(816,184,.8,-7):
                rect(-42,-42,84,84,b,7,p,4)
                text(0,0,'麺',60,p,None,0,True)
        else:
            rect(0,0,1024,256,b)
            for x in range(20,1001,198):
                line(f'M{x} 0V256','#b82b23',9)
            for x in (101,923):
                with group(x,27,1.006):
                    lantern(0,RED)
            text(512,100,title,152,p,n,4,True)
            rect(197,187,630,49,n)
            text(339,209,left,39,a,None,0,True)
            text(664,209,right,39,p,None,0,True)
            rect(13,13,998,230,'none',3,a,3)
    elif i==4:
        rect(0,0,1024,256,b if not j else p)
        if j:
            for x in range(14,1004,62):
                heart(x,30,13,k)
                heart(x,226,13,k)
            with group(107,133,.4):
                tea()
            with group(929,127,.424):
                parfait()
            text(514,110,title,110,b,None,0,True,.905)
            text(382,193,left,42,n,None,0,True)
            text(659,193,right,42,n,None,0,True)
            heart(518,194,14,b)
        else:
            scallop(0,18,1024,b,p)
            scallop(0,237,1024,b,p,-1)
            with group(121,131,.47):
                dress()
            with group(902,130,.47):
                tea()
            text(511,105,title,123,p,n,4,True)
            rect(258,174,510,45,k,20)
            text(387,194,left,38,n)
            text(641,194,right,38,n)
            heart(518,196,14,p)
    elif i==2 and j==0:
        rect(0,0,1024,256,p)
        path('M0 0H286L208 256H0Z',b)
        path('M290 0H304L225 256H212Z',k)
        with group(127,123,.52):
            chip()
        text(650,97,title,140,n,None,0,False,.84)
        path('M286 177H1024V256H258Z',b)
        rect(660,177,366,79,n)
        text(465,211,left,51,p)
        text(839,211,right,53,a)
        for x in range(930,1020,22):
            line(f'M{x} 17l-10 21',k,10)
    elif i==5:
        if j:
            field(i,3,1024,256)
            rect(16,16,992,224,'none',9,p,4)
            with group(867,120,.55,-5):
                cart()
            text(365,107,title,165,p,n,6,False,.95)
            rect(61,192,602,48,k)
            text(225,213,left,43,n)
            text(511,213,right,43,n)
        else:
            rect(0,0,1024,256,a)
            star(109,121,156,b,11,.72,.12,n,7)
            with group(120,125,1,-13):
                text(0,0,'得',140,p,n,6)
            text(630,93,title,158,b,p,6,False,.916)
            rect(266,183,725,53,n)
            text(457,207,left,48,p)
            text(805,207,right,48,a)
    elif i==6 and j==0:
        rect(0,0,1024,256,b)
        with group(132,122,.54):
            books()
        text(626,98,title,116,p,n,2,True,.90)
        line('M266 173H979M266 239H979',p,4)
        text(456,205,left,47,a,None,0,True)
        text(786,205,right,47,p,None,0,True)
    elif j==0:
        field(i,0,1024,256)
        rect(13,13,998,230,'none',12,p,4)
        path('M-20 253L275 253L372 0H-20Z',n)
        with group(156,127,.61):
            motif(i,0)
        with group(662,98,1,-2):
            sx = min(1.2,640/(146*len(title)))
            text(5,9,title,146,n,n,9,serif,sx)
            text(0,0,title,146,p,n,4,serif,sx)
        rect(315,184,339,54,n,6)
        rect(658,184,327,54,a,6)
        text(487,209,left,46,p)
        text(821,209,right,46,n)
    else:
        rect(0,0,1024,256,n)
        rect(0,0,1024,23,k)
        rect(0,233,1024,23,k)
        if i!=7:
            for x in range(26,1010,36):
                dot(x,15,6,p)
                dot(x,241,6,p)
        path('M740 24L810 24L722 232H659Z',b)
        with group(870,127,.57):
            motif(i,2 if i==0 else 1)
        rect(32,33,679,55,k,4)
        text(214,60,left,42,n if i in (2,7) else p)
        text(539,60,right,42,n if i in (2,7) else p)
        line('M375 44V77',p,3)
        with group(371,156,1,-1):
            text(0,0,title,130,p if i in (1,2,4,7) else a,None,0,serif,
                 min(1.22,679/(130*len(title))))


def blade(i,j):
    if i==7 and j<2:
        return device_blade(j)
    n,b,k,a,p = COLORS[i]
    if j==3:
        rect(0,0,128,512,n)
        for q,label in enumerate(BLADES[i][3]):
            y = 12+123*q
            rect(10,y,108,116,p,3)
            rect(10,y,108,52,k if q%2 else b,3)
            text(64,y+26,str(4-q)+'F',45,p if q%2==0 or i in (0,1,3) else n)
            text(64,y+83,label,46,n)
        return
    title=BLADES[i][j]
    filling=(b,p,n)[j]
    key=(p,n,a if i!=7 else p)[j]
    rect(0,0,128,512,filling)
    rect(12,12,104,488,'none',4,key,3)
    if j==1:
        rect(11,11,106,96,b,4)
        with group(64,59,.219):
            motif(i,0)
        y0,h = 119,372
    else:
        y0,h = 39,434
        for y in (30,482):
            if j==2:
                for x in (36,64,92):
                    dot(x,y,6,p)
            else:
                line(f'M29 {y}h70',key,6)
    count = len(title)
    for q,char in enumerate(title):
        with group(64,y0+h*(q+.5)/count):
            text(0,0,char,min(h/count*.97,117),key,None,0,i in (3,4,6),
                 min(.92,91/min(h/count*.97,117)))


def shelf_frame(i,levels):
    n,b,k,a,p = COLORS[i]
    rect(0,0,1024,256,n)
    for y in (15+i*111 for i in range(levels)):
        rect(0,y,1024,99 if levels==2 else 210,'#4d3544')
        rect(0,y,1024,35,'#745354')
        rect(0,y,1024,5,'#ffe3ad')
    for x in (13,504,990):
        rect(x,0,18,256,'#302634')
        rect(x+3,0,6,256,'#ad7866')


def shelf_trim(i,levels):
    n,b,k,a,p=COLORS[i]
    for y in ((112,223) if levels==2 else (223,)):
        rect(0,y,1024,32,n)
        rect(0,y,1024,5,a)
        for x in range(34,1004,119):
            rect(x,y+5,76,15,p)
            rect(x+2,y+6,23,13,'#e44e38')
            line(f'M{x+31} {y+10}h38 M{x+31} {y+15}h24',n,2)


def machine(i,j,q):
    n,b,k,a,p = COLORS[i]
    c = (RED,'#4168c0','#ff7b91','#4bb1bf',SUN)[q%5]
    rect(-73,-103,146,209,'#a47870',6,n,5)
    rect(-68,-99,136,198,p,5)
    if i==1 and j==1:
        rect(-61,-96,122,42,n,7)
        for x in (-40,0,40):
            star(x,-74,13,c,5,.63)
        rect(-57,-51,114,82,c,8,n,7)
        with group(0,-7,.165):
            if q%2:
                cub()
            else:
                ship()
        rect(-66,37,132,21,c,3)
        line('M-51 47L-51 22',n,5)
        dot(-51,22,9,RED,n,2)
        for x in (-21,1,23,45):
            dot(x,48,6,p,n,2)
        rect(-37,69,74,22,n,4)
        line('M-22 80h14M8 80h14',ICE,4)
    elif i==0:
        rect(-64,-91,128,116,c,13,n,4)
        for k in range(3):
            for l in range(3):
                capsule(-39+k*40,-69+l*35,19,(SUN,ICE,RED)[(l+k)%3],q*20+k*29)
        rect(-60,34,120,56,c,7,n,4)
        dot(-26,62,21,p,n,4)
        line('M-36 74L-15 50',n,8)
        rect(9,46,42,37,n,5)
    else:
        rect(-63,-83,126,124,'#57bdcb',8,n,5)
        rect(-63,-99,126,24,c)
        for x in (-45,-15,15,45):
            dot(x,-87,5,p)
        for k in (0,1):
            with group(-27+k*52,14,.171,q*13%50-25):
                cub()
        line('M6 -72V-38 M-4 -38L-24 -21L-18 -9 M16 -38L36 -21L30 -9',n,7)
        rect(-61,51,122,36,c,6)
        dot(-32,64,13,p,n,4)
        rect(5,57,44,23,n,4)


def lantern(x,c):
    with group(x,97):
        rect(-24,-100,48,180,INK,4)
        rect(-10,68,20,50,c,6)
        oval(0,-4,46,80,c,INK,4)
        for y in range(-68,65,16):
            line(f'M{-42+abs(y)//5} {y}h{84-abs(y)//5*2}',INK,2)
        text(0,-8,'食',60,CREAM,INK,3,True)


def display(i,j):
    n,b,k,a,p = COLORS[i]
    rng=Random(i+j*912)
    if i==7:
        return device_band(j)
    if i==3:
        if j==0:
            rect(0,0,1024,256,n)
            for q in range(5):
                x = 15+200*q
                item = (0,1,2,0,2)[q]
                rect(x,15,190,225,p,4)
                with group(x+95,101,.431,q*5%12-6):
                    motif(i,item)
                rect(x,186,190,54,b)
                text(x+95,210,('つけ麺','カレー','串焼','中華麺','串定食')[q],39,p,None,0,True)
        else:
            rect(0,0,1024,256,n)
            for x in range(0,1024,45):
                rect(x,0,37,256,'#99613e')
                rect(x,0,27,256,'#f5b863')
            rect(0,122,1024,24,'#5d231c')
            for q,label in enumerate('炭火焼定食'):
                x=131+155*q
                rect(x,0,148,158,b,8)
                line(f'M{x+9} 138h130',p,6)
                text(x+74,75,label,92,p,None,0,True)
            for x in (68,954):
                lantern(x,RED)
        return
    levels = 1 if (i,j) in ((0,0),(1,0),(1,1),(4,0),(6,1)) else 2
    shelf_frame(i,levels)
    if i==1 or (i==0 and j==0):
        for q in range(6):
            with group(102+164*q,119,.96):
                machine(i,j,q)
    elif i==4 and j==0:
        for q in range(6):
            x=103+164*q
            rect(x-71,35,142,180,'#cb706c',65,n,4)
            rect(x-62,40,124,153,'#673044',62)
            with group(x,127,.34):
                motif(i,q%2)
            line(f'M{x-48} 177v-72q4 -41 33 -47',p,4)
            heart(x,27,17,k,p)
    elif i==6 and j==1:
        for q in range(8):
            x=74+125*q
            with group(x,90,.37,(q%3-1)*7):
                record()
            with group(x,152,.36,(q%3-1)*-5):
                if q%2:
                    record()
                else:
                    books()
    else:
        for row in range(2):
            y=65+111*row
            if i==0:
                for q in range(12):
                    with group(61+82*q,y,.249,(-1)**q*6):
                        card(0,0,1,0,(q+row)%3)
            if i==2 and j==0:
                for q in range(8):
                    with group(80+123*q,y,.274,-7):
                        laptop()
            if i==2 and j==1:
                for q in range(10):
                    x=29+98*q
                    rect(x,y-45,95,94,n,4)
                    for l in range(6):
                        with group(x+12+l*13,y-6,.82,10):
                            rect(-5,-29,14,62,a if l%2 else '#a7d4dd',3)
                            rect(-5,-11,14,25,INK)
                            line('M-1 -5h4M-1 5h4',CREAM,3)
                    rect(x,y+2,95,45,b)
                    rect(x+8,y+8,74,30,p)
                    line(f'M{x+14} {y+17}h61 M{x+14} {y+26}h33',n,4)
            if i in (4,5):
                for q in range(18):
                    x=45+55*q
                    h=rng.randrange(62,86)
                    tint=rng.choice([p,a,k,b,SUN])
                    if i==4:
                        rect(x-22,y-34,44,77,tint,7,INK,3)
                        rect(x-21,y-45,42,17,a,4,n,3)
                        rect(x-20,y-17,40,44,p)
                        heart(x,y+1,14,k)
                    elif j==0:
                        rect(x-19,y+44-h,38,h,tint,6,INK,3)
                        rect(x-18,y+41-h,36,7,'#eeeccc',3)
                        rect(x-18,y+32,36,8,'#eeeccc',3)
                        dot(x,y+3,14,p,INK,2)
                        star(x,y+3,10,k,5,.62)
                    else:
                        rect(x-24,y+46-h,48,h,tint,2,n,3)
                        rect(x-22,y+50-h,44,10,p)
                        rect(x-22,y+20,44,16,b)
                        star(x,y+8,16,p,7,.7,.2,n,3)
            if i==6:
                x=24
                while x<986:
                    w=rng.randint(11,25)
                    h=rng.randint(76,94)
                    c=rng.choice([k,p,ICE,a,'#81bed2','#d07365'])
                    rect(x,y+46-h,w-2,h,c)
                    rect(x+1,y+55-h,w-4,8,n)
                    rect(x+1,y+21,w-4,11,b)
                    line(f'M{x+w//2} {y+66-h}V{y+13}',n,3)
                    x+=w
    shelf_trim(i,levels)


def svg():
    out.clear()
    out.append('<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="4096" '
               'viewBox="0 0 4096 4096" stroke-linejoin="round" stroke-linecap="round">')
    for i in range(len(CATEGORIES)):
        for key,draw in [('sign',sign),('blade',blade),('display',display),('hero',hero)]:
            for j in range(COUNTS[key]):
                x,y,w,h = bounds(i,key,j)
                with group(x,y):
                    uid=f'{key}{i}_{j}'
                    out.append(f'<defs><clipPath id="{uid}"><rect width="{w}" height="{h}"/></clipPath></defs>')
                    out.append(f'<g clip-path="url(#{uid})">')
                    draw(i,j)
                    out.append('</g>')
    out.append('</svg>')
    return '\n'.join(out)


def build():
    DEST.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='signage8-') as work:
        draft=Path(work)/'Front.svg'
        draft.write_text(svg(),encoding='utf-8')
        subprocess.run(['inkscape',str(draft),'--export-type=png','--export-png-color-mode=RGB_8',
                        '--export-filename='+str(DEST)],check=True,
                       env={**os.environ,'XDG_CACHE_HOME':work,'XDG_CONFIG_HOME':work})
    print('Wrote', DEST.name, DEST.stat().st_size, 'bytes')


if __name__=='__main__':
    build()
