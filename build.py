from pathlib import Path
import json,base64,os,re
from idioma import Tabela
os.chdir(Path(__file__).parent)
def read(p):return Path(p).read_text()
def font(name):return base64.b64encode(Path('vendor/Gambito'+name+'.woff2').read_bytes()).decode()
lib=read('vendor/chess.js').replace('export const ','const ').replace('  return {\n    /****','''  return {
    raw:{get board(){return board},moves:generate_moves,make:make_move,undo:undo_move,
         illegal:()=>king_attacked(swap_color(turn)),fifty:()=>half_moves>=100,draw:()=>half_moves>=100||insufficient_material()},
    /****''')
assert 'raw:{get board()' in lib
worker=lib+'\n'+read('src/engine.js')
casa=lib.replace('const Chess = function','const ChessComum = function')+'\n'+read('src/casa.js')
assert 'const ChessComum = function' in casa
script='const bridge="" /*LOCAL_ONLY*/;\nconst dados="" /*LOCAL_DATA*/;\nconst guardado=null /*LOCAL_STORE*/;\nconst versao="" /*VERSAO*/;\nconst ingles=false /*INGLES*/;\nconst icons='+read('vendor/icons.json')+';\nconst cburnett='+read('vendor/cburnett.json')+';\nconst setArtText='+json.dumps(read('vendor/pecas.json'),ensure_ascii=False).replace('</','<\\/')+';\nconst openingData='+read('vendor/aberturas.json')+';\nconst openingMoves='+read('vendor/aberturas-lances.json')+';\nconst endingData='+read('vendor/finais.json')+';\nconst workerCode='+json.dumps(worker)+';\n'+casa+'\n'+read('vendor/fsrs.js')+'\n'
parts=['pieces','corcel','conjuntos','sets','camera','cena','tres','guarda','app','giro','cubo','sons','analysis','history','notas','clock','timeForm','selfplay','study','variantes','pgn','appearance','treino','relatorio','grafico','biblioteca','bases','maquinas','mestres','motores','premove','roda','bolso','gente','repetir','finais','partida','paginas','encontro','estatisticas','linhas','parecer','estudos','abertura','corrida','guiada','torneio','aovivo','convite','ponte','apresenta','paineis','caderneta','escola','rascunho','menus','editor','barra','procurar']
# Os arquivos dividem o mesmo espaço de nomes. Duas funções iguais não dariam erro: a última venceria em silêncio.
owners={}
for part in parts:
    for name in re.findall(r'^(?:async )?(?:function|let|const|var|class) (\w+)',read('src/'+part+'.js'),re.M):
        if name in owners:raise SystemExit('Nome repetido: '+name+' em '+owners[name]+' e em '+part)
        owners[name]=part
b64=lambda f:base64.b64encode(Path(f).read_bytes()).decode()
css=read('src/style.css').replace('SANS)',font('Sans')+')').replace('SERIF)',font('Serif')+')')
credits='\n'.join(read('vendor/'+file) for file in ['OFL.txt','LUCIDE.txt','CBURNETT.txt','PECAS.txt','FSRS.txt','SCALACHESS.txt'])
def montar(corpo,dados,folha=lambda t:t):
    inteiro=dados+''.join(corpo(part+'.js',read('src/'+part+'.js'))+'\n' for part in parts)
    return folha(read('src/index.html')).replace('ICON_DATA',b64('icones/aba.webp')).replace('SIMBOLO_DATA',b64('icones/simbolo.webp')).replace('/*STYLE*/',css).replace('/*SCRIPT*/',inteiro).replace('</body>','<!--'+credits.replace('--','–')+'-->\n</body>')
Path('Gambito.html').write_text(montar(lambda arquivo,js:js,script))
# A página em inglês: os mesmos arquivos, com cada texto trocado pela tabela. O português é o original.
tabela=Tabela(json.loads(read('idiomas/en.json')))
def trocado(t,a,b):
    assert t.count(a)==1,a[:60];return t.replace(a,b)
em_ingles=trocado(trocado(script,'const ingles=false /*INGLES*/','const ingles=true /*INGLES*/'),read('vendor/aberturas.json'),read('vendor/aberturas.en.json'))
Path('Gambito.en.html').write_text(montar(tabela.codigo,em_ingles,lambda t:trocado(tabela.texto('index.html',t),'lang="pt-BR"','lang="en"')))
sobras=set(tabela.textos)-tabela.usados
if sobras:raise SystemExit('Tradução sem uso em idiomas/en.json: '+'; '.join(sorted(sobras)[:8]))

# Página do amigo convidado, servida por clube.py. Usa as mesmas regras, peças e sons.
som=read('src/sons.js')
som=som[som.index('const woods=['):som.index('let audio,')]
plain=read('vendor/chess.js').replace('export const ','const ')
amigo='(()=>{"use strict";\n'+plain+'\n'+som+'\nconst pieces='+read('vendor/cburnett.json')+';\n'+read('amigo/pagina.js')+'\n})()'
assert '</script' not in amigo
page=read('amigo/pagina.html').replace('ICON_DATA',b64('icones/aba.webp')).replace('SIMBOLO_DATA',b64('icones/simbolo.webp')).replace('/*STYLE*/',read('amigo/estilo.css').replace('SANS)',font('Sans')+')')).replace('/*SCRIPT*/',amigo)
Path('amigo.html').write_text(page.replace('</body>','<!--'+'\n'.join(read('vendor/'+f) for f in ['OFL.txt','CBURNETT.txt']).replace('--','–')+'-->\n</body>'))
