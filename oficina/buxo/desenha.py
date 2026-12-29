"""Buxo. Perfis de torno em (raio, y), do chão ao topo. Desenho em 100 × 100."""
from pathlib import Path
A = Path(__file__).resolve().parent
ORDEM = 'kqrbnp'

def pe(r):
    return [('M',0,90), ('L',r-2,90), ('C',r+1,90,r+1,82,r-2,82),
            ('C',r-2.6,79,r-4,77,r-7,76)]
def gola(r,y):
    return [('L',r-3,y+8),('C',r+1,y+8,r+1,y,r-3,y)]
def tampa(y):
    return [('L',0,y)]

REI = pe(35)+[('C',22,71,21,61,20,53)]+gola(26,45)+[
    ('L',19,45),('C',21,39,30,37,30,31),('C',30,24,13,22,0,22)]
DAMA = pe(31)+[('C',14,72,10,60,10,54)]+gola(23,46)+[
    ('L',16,46),('C',20,44,23,42,25,36)]+tampa(36)
TORRE = pe(35)+[('L',25,73),('L',22,48),('L',30,43),('L',30,37)]+tampa(37)
BISPO = pe(36)+[('C',9,74,6,66,6,60)]+gola(23,52)+[
    ('L',10,52),('C',24,44,16,31,3.5,23),('C',10,19,7,11,0,11)]
PEAO = pe(24.8)+[('C',11,73,9,68,9,65),('C',23.5,57,19,35,0,35)]
PE_CAVALO = pe(34)+[('C',24,75,20,74,16,74)]+tampa(74)
PERFIS = dict(zip(ORDEM,(REI,DAMA,TORRE,BISPO,PE_CAVALO,PEAO)))
# O contorno da cabeça sem as orelhas é também a matriz do relevo.
FRENTE = ('M19 77C19 65 27 61 40 55C48 51 53 46 52 42'
          'C47 47 40 48 33 48C28 53 23 61 18 61'
          'C15 61 14 59 13 58C6 58 3 51 6 45'
          'C10 38 19 34 25 26C28 22 31 21 34 20')
ORELHAS = 'C33 17 32 14 33 12.5C38 13 42 16 44 18C48 15 52 13 56 13C56 16 55 18 54 20'
NUCA = 'C40 18 47 18 54 20'
DORSO = ('C75 20 91 31 92 49C93 59 90 69 82 77'
         'C66 78 38 78 19 77Z')
CAVALO = FRENTE+ORELHAS+DORSO
CRINA = 'M59 27C78 35 82 51 74 68'
MAXILAR = 'M52 42C54 39 54 36 53 33'
CRUZ = [(-3.7,23),(-3.7,16.5),(-11,16.5),(-11,10),(-3.7,10),(-3.7,4),
        (3.7,4),(3.7,10),(11,10),(11,16.5),(3.7,16.5),(3.7,23)]
PONTAS = [(-36,22),(-18,15),(0,11),(18,15),(36,22)]
def caminho(p):
    def coord(pt,s=1): return f'{50+s*pt[0]:g} {pt[1]:g}'
    o = 'M'+coord(p[0][-2:])
    for q in p[1:]:
        o += q[0]+' '.join(coord(q[i:i+2]) for i in range(1,len(q),2))
    for i in range(len(p)-1,0,-1):
        q = p[i]
        o += q[0]+('' if q[0]=='L' else coord(q[3:5],-1)+' '+coord(q[1:3],-1)+' ')+coord(p[i-1][-2:],-1)
    return o+'Z'
def svg(k,preta):
    a,b,tr,tinta = ('#252120','#110f10','#0d0b0b','#fff9ea') if preta else ('#fff','#fff8e9','#151110','#151110')
    i = 'buxo-'+('b' if preta else 'w')+k
    g = f'<linearGradient id="{i}" x2="1" y2=".35"><stop offset=".2" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
    def corpo(d):
        w = 3.8 if k=='n' and d==CAVALO else 4
        return f'<path d="{d}" fill="url(#{i})" stroke="{tr}" stroke-width="{w}" stroke-linejoin="round"/>'
    def fio(d,w=3.3):
        return f'<path d="{d}" fill="none" stroke="{tinta}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
    p=PERFIS[k]
    r=p[1][1]-1
    t=corpo(caminho(p))
    if k=='k':
        t=corpo('M'+'L'.join(f'{x+50} {y}' for x,y in CRUZ)+'Z')+t
        t+=fio('M22 31H78M31 45H69M30 53H70')
    if k=='q':
        t+=corpo('M25 36L14 22Q27 31 35 31L32 15Q39 28 44 31L50 11L56 31Q61 28 68 15L65 31Q73 31 86 22L75 36Z')
        t+=''.join(f'<circle cx="{50+x}" cy="{y}" r="4.7" stroke="{tr}" stroke-width="3.6" fill="url(#{i})"/>' for x,y in PONTAS)
        t+=fio('M26 36H74M34 46H66M38 54H62')
    if k=='r':
        t=corpo(caminho(p)[:-1].replace("L50 37L20 37","V25H68V35H57V25H43V35H32V25H20V37")+"Z")
        t+=fio('M22 43H78M25 73H75')
    if k=='b':
        t+=fio('M35 52H65M37 60H63')
        t+=f'<path d="M63.5 30L48 44" fill="none" stroke="{tinta}" stroke-width="4.7"/>'
    if k=='p': t+=fio('M41 65H59')
    if k=='n':
        t=corpo(CAVALO)+fio(CRINA,4.5)+fio(MAXILAR)+corpo(caminho(p))
        t+=f'<path fill="{tinta}" d="M29 32Q33 25 41 28Q38 35 29 32ZM10 51Q10 45 16 47Q16 52 10 51Z"/>'
    t+=fio(f'M{50-r} 82H{50+r}')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><defs>{g}</defs>{t}</svg>\n'
if __name__=='__main__':
    for c in 'wb':
        for k in ORDEM:
            (A/f'entrega/plano/{c+k}.svg').write_text(svg(k,c=='b'))
