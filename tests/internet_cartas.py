#!/usr/bin/env python3
"""Partida por correspondência pelo servidor instalado. Uso: python3 -B tests/internet_cartas.py https://endereço ["comando que reinicia o servidor"]

A chave vem do chaveiro, fica na memória e nunca é mostrada. Os dados do Seadevil de quem usa o computador não são tocados. A partida é de teste e acaba em abandono.
"""
import subprocess, sys, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import chaves
chave = chaves.ler('convites')
from navegador import Amigo, Page, READY, abrir_convite, check, serve
import convite, correio, gambito

site = convite.limpo(sys.argv[1])
correio.PASSO, avisos = 5, []
correio.avisar = avisos.append
app, url = serve()
chaves.memoria['convites'] = chave
convite.anotar(servidor=site)
p = Page(url)
p.until(READY)
abrir_convite(p)
p.click('makeInvite')
p.until("!!$('mailLink')&&room.cartas.length===1", 15)
link = p.js("$('mailLink').value")
check(link.startswith(site + '/c/'), True, 'o link é da internet')
p.js("closeModal()")
a = Amigo(link)
a.diz('3 dias por lance', 15)
a.entra('Ana')
p.until("!$('mailBar').hidden&&$('mailTitle').textContent==='Sua vez contra Ana'", 20)
p.click('mailOpen')
p.until("liveOn()&&live.mail&&human==='w'&&locked", 15)
p.play('e2e4')
a.diz('Jogue quando puder', 15)
p.click('liveLater')
p.until("!live&&!locked", 15)
a.js("navigator.clipboard.writeText=t=>{window.copiado=t;return Promise.resolve()}")
a.toca('Copiar meu link de volta')
a.until('!!window.copiado')
volta = a.js('copiado')
a.close()
print('convite, entrada, primeiro lance e link de volta: certos', flush=True)
if len(sys.argv) > 2:
    subprocess.run(sys.argv[2], shell=True, check=True)
    time.sleep(4)
    print('servidor reiniciado no meio da partida', flush=True)
b = Amigo(volta, (1280, 800))
b.diz('Jogue quando puder', 20)
avisos.clear()
b.joga('e7e5')
p.until("!$('mailBar').hidden&&$('mailTitle').textContent.startsWith('Sua vez')", 30)
check(avisos, ['Sua vez na partida contra Ana.'])
p.click('mailOpen')
p.until("liveOn()&&path.length===3&&locked", 15)
p.shot('rede-carta')
p.click('liveResign'); p.click('liveResign')
p.until("!liveOn()&&!!ended&&!locked", 15)
b.diz('Você venceu', 15)
check([p.errors, b.errors], [[], []], 'erros no console')
b.close(); p.close(); gambito.fechar()
print('CORRESPONDÊNCIA CERTA')
