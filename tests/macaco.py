"""Clica ao acaso por toda a interface e acusa qualquer erro de JavaScript ou tela travada.

Uso: python3 -B tests/macaco.py [semente] [segundos] [casa]
Com "casa", começa numa partida de crazyhouse com os motores da variante (precisa de GAMBITO_CASA).
Dados temporários, motor de verdade e nenhum acesso à internet: o que baixa ou sai da página fica de fora.
"""
import random, sys, time
semente, segundos = int((sys.argv + ['1'])[1]), int((sys.argv + ['1', '50'])[2] if len(sys.argv) > 2 else 50)
casa = 'casa' in sys.argv[3:]
sys.argv = sys.argv[:1]
import navegador as n

ALVOS = '''(()=>{const seen=e=>{const r=e.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;if(r.width<4||x<0||y<0||x>innerWidth||y>innerHeight)return false;const t=document.elementFromPoint(x,y);return t===e||e.contains(t)}
 return [...document.querySelectorAll('button,summary,[data-s],#edBoard .sq,input[type=checkbox],select')].filter(e=>!e.disabled&&seen(e)&&!/baix|conta|entrar|lichess|instal|tela cheia|procurar arquivo/i.test(e.textContent+(e.title||''))&&e.type!=='file').map(e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,e.tagName,e.id||e.textContent.trim().slice(0,30)]})})()'''
PARTIDA = "readGame('[White \"Ana\"] [Black \"Bia\"] 1.e4 e5 2.Nf3 Nc6 3.Bb5 a6 4.Ba4 Nf6 5.O-O Be7 6.Re1 b5 7.Bb3 d6 8.c3 O-O 9.h3 Nb8 10.d4 Nbd7 *')"

if casa:PARTIDA = "readGame('[Variant \"Crazyhouse\"] 1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. Ng5 d5 5. exd5 Nxd5 6. Bxd5 Qxd5 7. N@c3 Qxg2 8. Nxf7 Qxh1+ 9. Ke2 Kxf7 10. P@g6+ hxg6 *')"


def main():
    sorte = random.Random(semente)
    if casa:
        import motores
        n.loja_casa()
        for m in motores.catalogo():motores.tarefa_baixar(m['id'])
    app, url = n.serve()
    p = n.Page(url, sorte.choice([(1360, 900), (1920, 1080), (1100, 700), (800, 900)]))
    p.until(n.READY)
    p.js("window.confirm=()=>%s;window.open=()=>null;HTMLAnchorElement.prototype.click=function(){}" % ('true' if semente % 2 else 'false'))
    p.js(PARTIDA)
    passos, fim = [], time.monotonic() + segundos
    try:
        while time.monotonic() < fim:
            q = sorte.random()
            if q < .8:
                alvos = p.js(ALVOS)
                if not alvos:
                    p.key('Escape')
                    continue
                # Casas do tabuleiro são 64: sem isto, quase todo clique cairia nelas.
                casas = [a for a in alvos if a[2] == 'DIV']
                resto = [a for a in alvos if a[2] != 'DIV']
                x, y, tipo, nome = sorte.choice(casas if casas and (not resto or sorte.random() < .3) else resto)
                passos.append(nome or 'casa')
                # A tela pode ter mudado desde a escolha: só mexe se ainda houver uma lista ali.
                if tipo == 'SELECT':p.js("(e=>{if(e?.tagName!=='SELECT')return;e.selectedIndex=%d%%e.options.length;e.onchange?.()})(document.elementFromPoint(%f,%f))" % (sorte.randrange(9), x, y))
                else:p.press(x, y)
            elif q < .97:
                t = sorte.choice(['ArrowLeft', 'ArrowRight', 'Home', 'End', 'Escape', 'Enter', 'h', 'f', 'a', 's', 'x', 'b', 't'])
                passos.append('tecla ' + t)
                p.key(t)
            else:
                passos.append('nova partida')
                p.js("if(!locked&&!trial&&!duel){closeModal();%s}" % PARTIDA)
            if p.errors:raise AssertionError(p.errors)
        # Depois de tudo, o caminho de volta tem de funcionar.
        p.js("closeModal();closeMenu();if(trial)endTrial?.();$('home').click()")
        time.sleep(.5)
        n.check(p.js("[typeof g.fen(),!$('grid')||$('grid').children.length]"), ['string', 64])
        n.check(p.errors, [])
    except Exception as e:
        print('SEMENTE', semente, '|', ' > '.join(passos[-14:]))
        print(str(e)[:900])
        return 1
    print('semente %d: %d passos sem erro' % (semente, len(passos)))


if __name__ == '__main__':sys.exit(main())
