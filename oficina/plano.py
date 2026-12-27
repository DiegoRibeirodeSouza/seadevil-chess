"""Peças planas (SVG) em que o contorno do corpo é a própria figura matemática: python3 plano.py → plano/aurea e plano/fibonacci.

Áurea. Uma só curva, a espiral áurea r = a·φ^(θ/90°), sem esticar, em tamanhos diferentes. De cada lado ela abre na base, sobe pelo
corpo e se enrola no capitel. A altura do corpo é a·(φ + 1/φ) = a·√5. Copa do rei, pétalas da dama e gota do bispo são arcos da mesma espiral.
O cavalo-marinho é a faixa entre a espiral e ela mesma dividida por φ.

Fibonacci. Meias larguras 13, 8, 5, 3, 2, 1. Entre uma e a seguinte cabe exatamente um quarto de círculo de raio 5, 3, 2, 1, porque
F(n) − F(n−1) = F(n−2). O bispo é a ogiva do triângulo 5, 12, 13. O cavalo-marinho é a espiral de quartos de círculo 21, 13, 8, 5, 3, 2.
"""
import math
from pathlib import Path
import numpy as np

PHI = (1 + 5 ** .5) / 2
CX = 32
AQUI = Path(__file__).parent
G = math.radians


def n(v):return f'{v:.2f}'.rstrip('0').rstrip('.')


def curva(p, move=True):
    """Pontos amostrados → curvas de Bézier que passam por todos eles."""
    p = np.asarray(p, float);t = np.vstack([(p[1] - p[0]) * 2, p[2:] - p[:-2], (p[-1] - p[-2]) * 2]) / 6
    d = f'{"M" if move else "L"}{n(p[0][0])} {n(p[0][1])}'
    for i in range(len(p) - 1):
        a, b = p[i] + t[i], p[i + 1] - t[i + 1]
        d += f'C{n(a[0])} {n(a[1])} {n(b[0])} {n(b[1])} {n(p[i + 1][0])} {n(p[i + 1][1])}'
    return d


def el(t, **k):return f'<{t} ' + ' '.join(f'{a.replace("_", "-")}="{n(v) if isinstance(v, (int, float)) else v}"' for a, v in k.items()) + '/>'
def path(d, **k):return el('path', d=d, **k)
def disco(x, y, r, **k):return el('circle', cx=x, cy=y, r=r, **k)
def espelho(p):return np.asarray(p)[::-1] * [-1, 1] + [2 * CX, 0]
def par(p):
    """Contorno simétrico: a curva da direita e o reflexo dela."""
    return curva(p) + curva(espelho(p), False) + 'Z'


def aurea_arco(c, a, de, ate, cresce=1, passo=12):
    """Espiral áurea em volta de c, em graus de tela (0 direita, 90 baixo). O raio vale a em 'de' e cresce (ou cai) φ por quarto de volta."""
    g = np.linspace(de, ate, max(3, int(abs(ate - de) / passo) + 1));r = a * PHI ** (cresce * np.abs(g - de) / 90)
    return np.c_[c[0] + r * np.cos(np.radians(g)), c[1] + r * np.sin(np.radians(g))]


# ------------------------------------------------------------------ Áurea
def aurea(p, cor):
    F, E, O = {'w': ('#fbf4e4', '#40301d', '#d39a3f'), 'b': ('#43305c', '#150e20', '#e4b45a')}[cor]
    out = '';CHAO = 57.4

    def coluna(a, haste, volta=290):
        """Base, corpo e capitel numa linha só. a é o raio na altura da haste; haste, a meia largura ali.
        O contorno sobe pela espiral, enrola 'volta' graus além do alto e volta por outra espiral, que se fecha com ela na ponta do rolo."""
        nonlocal out
        h = 3.4;px, py = CX + haste + a, CHAO - h - a * PHI
        sobe = aurea_arco((px, py), a * PHI, 90, 270 + volta, -1)
        g = np.linspace(270 + volta, 270, 24);raio = a * PHI ** (-(g - 180) / 90)
        abre = PHI ** (.62 * (270 + volta - g) / volta)                 # a faixa do rolo engrossa por igual razão até o alto
        desce = np.c_[px + raio * abre * np.cos(np.radians(g)), py + raio * abre * np.sin(np.radians(g))]
        larg = max(desce[:, 0].max(), px) - CX
        d = curva(sobe) + curva(desce, False)
        e, f = espelho(desce), espelho(sobe)
        out += path(f'M{n(CX - larg)} {CHAO}V{n(CHAO - h)}H{n(CX + larg)}V{CHAO}Z') + path(d + curva(e, False) + curva(f, False) + 'Z')
        return desce[-1][1], larg

    if p == 'P':
        y, w = coluna(7.2, 2.6);r = 7.2 * PHI ** .12;out += disco(CX, y - r * .84, r)
    if p == 'R':
        y, w = coluna(9.4, 4.4)
        # Retângulo áureo, com as ameias na razão φ : 1 : φ : 1 : φ.
        L = 26;H = L / PHI;u = L / (3 * PHI + 2);x = CX - L / 2;d = f'M{n(x)} {n(y + .6)}V{n(y - H)}'
        for i in range(5):d += f'h{n(u * (PHI if i % 2 == 0 else 1))}' + ('' if i == 4 else f'v{n(H / PHI ** 2 * (1 if i % 2 == 0 else -1))}')
        out += path(d + f'V{n(y + .6)}Z')
    if p == 'B':
        y, w = coluna(8.6, 3);a = 6.6
        # Gota: a espiral que sai do eixo embaixo e volta a ele em cima.
        g = np.linspace(75, -89, 800);r = a * PHI ** ((90 - g) / 90);X = r * np.cos(np.radians(g));d = .66 * a;k = X.argmax()
        lo, up = g[np.abs(X[:k] - d).argmin()], g[k + np.abs(X[k:] - d).argmin()]
        ini = a * PHI ** ((90 - lo) / 90);gota = aurea_arco((CX - d, y - ini * math.sin(G(lo)) + 1), ini, lo, up)
        gota[0][0] = gota[-1][0] = CX
        out += path(par(gota)) + disco(CX, gota[-1][1] - 1.2, 2.6)
        corte = aurea_arco((CX + 7.6, y - 6), 6.4, 258, 196);out += path(curva(corte), fill='none')
    if p == 'Q':
        y, w = coluna(9.6, 4);o = (CX, y + 1.4)
        for i in (-2, 2, -1, 1, 0):
            L = 25 / PHI ** (abs(i) * .22);ang = 32 * i
            e = aurea_arco((0, 0), 1, 90 + 62, 90 - 62 + 14);e -= e[0];k = e[-1];giro = np.array([[k[0], k[1]], [-k[1], k[0]]]) / (k @ k)
            e = e @ giro.T                                             # corda deitada, de 0 a 1
            lado = np.c_[CX + e[:, 1] * L * np.sign(e[len(e) // 2][1]), o[1] - e[:, 0] * L]
            out += f'<g transform="rotate({n(ang)} {n(o[0])} {n(o[1])})">' + path(par(lado)) + disco(CX, o[1] - L - .6, 2.5 / PHI ** (abs(i) * .22), fill=O) + '</g>'
    if p == 'K':
        y, w = coluna(9.6, 4);a = 13
        q = (CX + 4.9, y - a * math.sin(G(100)) + 1.2)
        lobo = aurea_arco(q, a, 111.4, -330, -1);lobo[0][0] = CX;cruz_y = q[1]
        fora = np.vstack([aurea_arco(q, a, 111.4, -180, -1), [[CX, q[1] + 2.4]]]);fora[0][0] = CX
        # A copa é o contorno dos dois lóbulos; a mesma linha continua para dentro, como no capitel.
        out += '@CRUZ@' + path(curva(fora[:-1]) + f'L{CX} {n(q[1] + 2.4)}' + curva(espelho(fora[:-1]), False) + 'Z')
        out += ''.join(path(curva(v), fill='none') for v in (lobo, lobo * [-1, 1] + [2 * CX, 0]))
        b = 4.3;t = b / PHI ** 2;cy = cruz_y - a / PHI ** 2.24 - b - .4;top = cy - b
        # Cruz pátea: cada quina é um quarto de volta da espiral.
        c = f'M{n(CX - t * 1.25)} {n(top)}H{n(CX + t * 1.25)}Q{n(CX + t * .7)} {n(cy - t)} {n(CX + b)} {n(cy - t * 1.25)}V{n(cy + t * 1.25)}Q{n(CX + t * .7)} {n(cy + t)} {n(CX + t * 1.25)} {n(cy + b)}V{n(cruz_y + 4)}H{n(CX - t * 1.25)}V{n(cy + b)}Q{n(CX - t * .7)} {n(cy + t)} {n(CX - b)} {n(cy + t * 1.25)}V{n(cy - t * 1.25)}Q{n(CX - t * .7)} {n(cy - t)} {n(CX - t * 1.25)} {n(top)}Z'
        out = out.replace('@CRUZ@', path(c, fill=O))
    if p == 'N':
        out = cavalo_aureo(O, CHAO)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><g fill="{F}" stroke="{E}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">{out}</g></svg>'


def cavalo_aureo(O, CHAO):
    """Uma espiral só: cauda no centro, barriga, costas, nuca. Por dentro corre a mesma espiral, dividida por φ."""
    c = np.array([32.4, 42.6]);topo = 29.4;fim = -112                  # raio de fora no alto (−90°); a cabeça começa em 'fim'
    r = lambda g:topo * PHI ** ((-90 - g) / 90)                        # g em graus de tela, crescendo para dentro da cauda
    g = np.arange(fim, 420 + 1, 12.);fora = np.c_[r(g) * np.cos(np.radians(g)), r(g) * np.sin(np.radians(g))] + c
    k = 1 / PHI;gi = g[g <= 408];dentro = np.c_[k * r(gi) * np.cos(np.radians(gi)), k * r(gi) * np.sin(np.radians(gi))] + c
    s = ''
    # Barbatanas nas costas: triângulos na mesma proporção do raio, a cada 1/φ³ de volta, por isso encolhem como a espiral.
    for i in range(5):
        a = -104 + i * 360 / PHI ** 5 * .92;q = r(a);w = 6.2 if i else 6.6
        P = lambda ang, m:c + m * r(ang) * np.array([math.cos(G(ang)), math.sin(G(ang))])
        u, v, z = P(a - w, .97), P(a + 5, 1 + PHI ** -3.4), P(a + w * 1.5, .97)
        s += path(f'M{n(u[0])} {n(u[1])}L{n(v[0])} {n(v[1])}L{n(z[0])} {n(z[1])}Z', fill=O)
    larg = 15;s += path(f'M{n(32.4 - larg)} {CHAO}V{n(CHAO - 3.4)}H{n(32.4 + larg)}V{CHAO}Z')
    s += path(curva(fora) + curva(dentro[::-1], False) + 'Z')
    # Cabeça: gota de espiral áurea; o focinho é a ponta dela.
    f = (fora[0] + dentro[0]) / 2;R = np.linalg.norm(fora[0] - dentro[0]) / 2 * PHI ** .22
    dirf = G(150)                                                      # para onde o focinho aponta
    cc = f + np.array([-1.2, .6])
    ax, ay = np.array([math.cos(dirf), math.sin(dirf)]), np.array([-math.sin(dirf), math.cos(dirf)])
    # Lado de cima e de baixo: meia largura R·φ^(−3x/L) a partir do olho, como a própria espiral desenrolada.
    L = R * PHI ** 1.9;xs = np.linspace(0, 1, 7);m = R * PHI ** (-3.1 * xs)
    cima = np.array([cc + ax * (x * L) - ay * v for x, v in zip(xs, -m)]);baixo = np.array([cc + ax * (x * L) - ay * v for x, v in zip(xs, m)])
    nuca = np.array([cc + R * (math.cos(t) * -ax + math.sin(t) * ay) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)])
    s += path(curva(nuca) + curva(cima[1:], False) + curva(baixo[::-1][:-1], False) + 'Z') + disco(cc[0] + .2, cc[1] - 1, 1.7, fill=O)
    return s


# ------------------------------------------------------------------ Fibonacci
def fibonacci(p, cor):
    T = {'w': ['#fffaf0', '#fbe9c4', '#f5d190', '#eeb163', '#e18f45', '#c96d30'], 'b': ['#8fd0d2', '#5aabb8', '#3a869f', '#2a6484', '#204765', '#183049']}[cor]
    E = {'w': '#3a2a22', 'b': '#0b1522'}[cor]
    U = 1.2;out = '';y = 0.
    X = lambda v:n(CX + v * U)
    Y = lambda v:n(57.6 - v * U)

    def bloco(m, h, t):
        nonlocal out, y
        out += path(f'M{X(-m)} {Y(y)}V{Y(y + h)}H{X(m)}V{Y(y)}Z', fill=T[t]);y += h
    def arco(m0, m1, t, cheio=False):
        """Quarto de círculo que leva a meia largura m0 a m1. O raio é a diferença: outro número da sequência. Cavado ou cheio."""
        nonlocal out, y
        r = abs(m1 - m0);s = int((m1 < m0) != cheio)
        out += path(f'M{X(m0)} {Y(y)}A{n(r * U)} {n(r * U)} 0 0 {s} {X(m1)} {Y(y + r)}H{X(-m1)}A{n(r * U)} {n(r * U)} 0 0 {s} {X(-m0)} {Y(y)}Z', fill=T[t]);y += r

    if p == 'P':
        U = 1.34
        bloco(8, 2, 5);arco(8, 5, 4);arco(5, 3, 3);bloco(3, 3, 2);arco(3, 5, 3)
        out += f'<circle cx="{CX}" cy="{Y(y + 5)}" r="{n(5 * U)}" fill="{T[1]}"/>'
    if p == 'R':
        bloco(13, 3, 5);arco(13, 8, 4);arco(8, 5, 3);bloco(5, 5, 2);arco(5, 8, 3);y0 = y
        # Taça e quatro ameias de 5 com três vãos de 2: 26 = 2 × 13.
        d = f'M{X(-8)} {Y(y)}A{n(5 * U)} {n(5 * U)} 0 0 0 {X(-13)} {Y(y + 5)}V{Y(y + 13)}';x = -13
        for i in range(7):
            x += 5 if i % 2 == 0 else 2;d += f'H{X(x)}' + ('' if i == 6 else f'V{Y(y + (8 if i % 2 == 0 else 13))}')
        out += path(d + f'V{Y(y + 5)}A{n(5 * U)} {n(5 * U)} 0 0 0 {X(8)} {Y(y)}Z', fill=T[1])
    if p == 'B':
        bloco(13, 3, 5);arco(13, 8, 4);arco(8, 5, 3);arco(5, 3, 2);bloco(3, 5, 1);arco(3, 5, 2);bloco(8, 2, 4)
        # Ogiva: dois círculos de raio 13 com os centros 5 além do eixo. A altura dá 12 exatos (5² + 12² = 13²). Embaixo, arcos de raio 3.
        r = n(13 * U)
        out += path(f'M{X(5)} {Y(y)}A{n(3 * U)} {n(3 * U)} 0 0 0 {X(8)} {Y(y + 3)}A{r} {r} 0 0 0 {X(0)} {Y(y + 15)}A{r} {r} 0 0 0 {X(-8)} {Y(y + 3)}A{n(3 * U)} {n(3 * U)} 0 0 0 {X(-5)} {Y(y)}Z', fill=T[1])
        out += f'<circle cx="{CX}" cy="{Y(y + 16)}" r="{n(2 * U)}" fill="{T[3]}"/>' + path(f'M{X(7)} {Y(y + 7)}L{X(2)} {Y(y + 5)}', fill='none')
    if p == 'Q':
        bloco(13, 3, 5);arco(13, 8, 4);arco(8, 5, 3);arco(5, 3, 2);bloco(3, 8, 1);arco(3, 5, 2);arco(5, 8, 3)
        # Taça 8 → 13 e quatro mordidas de diâmetro 5, 8, 8, 5: somam 26.
        q = n(5 * U);t = y + 13
        d = f'M{X(-8)} {Y(y)}A{q} {q} 0 0 0 {X(-13)} {Y(y + 5)}V{Y(t)}';x = -13
        for v in (5, 8, 8, 5):x += v;d += f'A{n(v / 2 * U)} {n(v / 2 * U)} 0 0 0 {X(x)} {Y(t)}'
        out += path(d + f'V{Y(y + 5)}A{q} {q} 0 0 0 {X(8)} {Y(y)}Z', fill=T[1])
        for v in (-13, -8, 0, 8, 13):out += f'<circle cx="{X(v)}" cy="{Y(t + 1)}" r="{n((3 if v == 0 else 2) * U * .9)}" fill="{T[4]}"/>'
    if p == 'K':
        bloco(13, 3, 5);arco(13, 8, 4);arco(8, 5, 3);arco(5, 3, 2);bloco(3, 5, 1);arco(3, 5, 2);arco(5, 8, 3);arco(8, 13, 1)
        arco(13, 8, 2, True);arco(8, 5, 3, True);arco(5, 3, 4, True)
        out += path(f'M{X(-1.5)} {Y(y)}V{Y(y + 2)}H{X(-4)}V{Y(y + 5)}H{X(-1.5)}V{Y(y + 8)}H{X(1.5)}V{Y(y + 5)}H{X(4)}V{Y(y + 2)}H{X(1.5)}V{Y(y)}Z', fill=T[5])
    if p == 'N':
        U = 1.12
        bloco(13, 3, 5);b = y
        # Espiral de quartos de círculo. Cada placa tem por fora F(n) e por dentro F(n−1): a largura é F(n−2).
        quartos = []
        raios = [21, 13, 8, 5, 3, 2]
        # O quarto de 21 vai do alto (90°) à direita (0°); os seguintes continuam no sentido do relógio, com o centro andando F(n) − F(n+1).
        ax, ay = 2.5 - 10, b + 13;ang = 90
        for i, r in enumerate(raios):
            fibo = {21: 13, 13: 8, 8: 5, 5: 3, 3: 2, 2: 1}[r];q = lambda m, a:(ax + m * math.cos(G(a)), ay + m * math.sin(G(a)))
            A, B2, C, D = q(r, ang), q(r, ang - 90), q(fibo, ang - 90), q(fibo, ang)
            quartos.append(path(f'M{X(A[0])} {Y(A[1])}A{n(r * U)} {n(r * U)} 0 0 1 {X(B2[0])} {Y(B2[1])}L{X(C[0])} {Y(C[1])}A{n(fibo * U)} {n(fibo * U)} 0 0 0 {X(D[0])} {Y(D[1])}Z', fill=T[(1, 2, 3, 4, 5, 5)[i]]))
            if i == 0:cab = (A, D, (ax, ay))
            prox = raios[i + 1] if i + 1 < len(raios) else 1
            ax, ay = ax + (r - prox) * math.cos(G(ang - 90)), ay + (r - prox) * math.sin(G(ang - 90));ang -= 90
        ca = cab[2]
        for i, (a, h) in enumerate(((80, 5), (62, 5), (47, 3), (34, 3), (23, 2))):
            f = lambda m, a:(ca[0] + m * math.cos(G(a)), ca[1] + m * math.sin(G(a)));w = h * 1.35
            u, v, z = f(20.6, a + w), f(21 + h, a), f(20.6, a - w);out += path(f'M{X(u[0])} {Y(u[1])}L{X(v[0])} {Y(v[1])}L{X(z[0])} {Y(z[1])}Z', fill=T[4])
        out += ''.join(quartos[::-1])
        hx, hy = ca[0], ca[1] + 16
        out += path(f'M{X(hx - 3)} {Y(hy + 1)}L{X(hx - 13)} {Y(hy - 4)}L{X(hx - 13)} {Y(hy - 7)}L{X(hx - 3)} {Y(hy - 5)}Z', fill=T[2])
        out += f'<circle cx="{X(hx)}" cy="{Y(hy)}" r="{n(5 * U * 1.05)}" fill="{T[0]}"/><circle cx="{X(hx - 1)}" cy="{Y(hy + 1)}" r="{n(1.5 * U)}" fill="{T[5]}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><g stroke="{E}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">{out}</g></svg>'


if __name__ == '__main__':
    for nome, f in (('aurea', aurea), ('fibonacci', fibonacci)):
        d = AQUI / 'plano' / nome;d.mkdir(parents=True, exist_ok=True)
        for c in 'wb':
            for p in 'KQRBNP':(d / f'{c}{p}.svg').write_text(f(p, c))
