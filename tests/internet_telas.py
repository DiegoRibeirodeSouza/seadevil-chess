#!/usr/bin/env python3
"""O Seadevil e a página do amigo jogando pelo servidor instalado. Uso: python3 -B tests/internet_telas.py https://endereço

A chave vem do chaveiro, fica na memória e nunca é mostrada. Os dados do Seadevil de quem usa o computador não são tocados.
"""
import sys, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import chaves
chave = chaves.ler('convites')
from navegador import Amigo, Page, READY, check, convidar, serve
import convite, gambito

site = convite.limpo(sys.argv[1])
app, url = serve()
chaves.memoria['convites'] = chave
convite.anotar(servidor=site)
p = Page(url)
p.until(READY)
link = convidar(p)
check(link.startswith(site + '/c/'), True)
p.shot('rede-convite')
a = Amigo(link)
a.diz('Diego convidou você')
a.shot('rede-amigo-porta')
a.entra('Ana')
p.until("liveOn()&&live.friend&&human==='w'&&locked", 15)
esperas = []
for i, m in enumerate(('e2e4', 'e7e5', 'g1f3', 'b8c6', 'f1c4', 'g8f6')):
    p.until('!live.sending', 10)
    t = time.monotonic()
    a.joga(m) if i % 2 else p.play(m)
    if i % 2:p.until('path.length===%d' % (i + 2), 10)
    else:a.diz('Sua vez', 10)
    esperas.append(round((time.monotonic() - t) * 1000))
print('do clique num lado ao aviso no outro, em ms:', esperas)
a.shot('rede-amigo-jogo')
p.shot('rede-partida')
a.cdp('Page.reload')
a.until("document.readyState==='complete'&&!!document.getElementById('table')", 15)
a.diz('Vez do adversário', 15)
p.click('liveResign')
p.click('liveResign')
a.until("document.getElementById('news').innerText.includes('ganhou')||document.getElementById('news').innerText.includes('venceu')||document.getElementById('news').innerText.includes('abandon')", 10)
p.until('!locked', 10)
print('fim no celular:', a.js("document.getElementById('news').innerText").replace(chr(10), ' | '))
a.shot('rede-amigo-fim')
check([p.errors, a.errors], [[], []], 'erros no console')
a.close(); p.close(); gambito.fechar()
print('TELAS CERTAS')
