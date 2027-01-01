// Barra de menus, como nos outros programas. Cada item usa a mesma ação do botão que já existe na tela.
const leaveTrial=f=>()=>trial?reviewTrials():f()
const onDesk=f=>()=>{closePage();f()}
const press=id=>onDesk(()=>$(id).click())
const cannot=id=>$(id).disabled||locked
const playItem=(t,f)=>({t,off:locked||liveOn(),run:()=>{if(locked||liveOn())return say(lockText);f()}})
const menuTree=()=>[
 ['Arquivo',[
  {t:'Tabuleiro novo',run:()=>$('home').click()},
  {t:'Tabuleiro novo de crazyhouse',run:leaveTrial(newCasa),off:locked},
  {t:'Montar posição',run:()=>openEditor(),off:locked},
  {t:'Abrir PGN ou posição…',run:()=>$('import').click()},
  {t:'Salvar estudo…',run:press('save'),off:cannot('save')},
  {t:'Exportar…',run:press('export')},
  {t:'Imprimir ou salvar em PDF…',run:onDesk(printGame),off:liveOn()||path.length<2||hiding()},
  {t:'Copiar imagem do tabuleiro',run:()=>view==='editor'?copyBoard():onDesk(copyBoard)(),off:liveOn()},
  {t:'Copiar posição (FEN)',run:()=>view==='editor'?copyFen():onDesk(copyFen)(),off:liveOn()||view==='editor'&&$('edGo').disabled},null,
  {t:'Minhas partidas e bases',run:leaveTrial(openBases)},
  {t:'Estudos salvos',run:leaveTrial(library)},
  {t:'Cópia de segurança dos estudos',run:backup},
  ...(dados?[{t:'Guardar cópia completa…',run:fullCopy,off:locked},{t:'Restaurar cópia completa…',run:restoreCopy,off:locked}]:[])]],
 ['Editar',editItems().map(m=>m&&{...m,run:onDesk(m.run)})],
 ['Jogar',[
  playItem('Nova partida…',()=>newGame()),
  ...(dados?[playItem('Convidar um amigo…',leaveTrial(openInvite)),{t:'Partidas por correspondência…',run:leaveTrial(openMail),off:liveOn()&&!live.mail},playItem('Jogar no Lichess…',leaveTrial(openLobby))]:[]),null,
  {t:'Máquina joga desta posição…',run:press('duel'),off:cannot('duel')},
  ...(facing()&&!ended?[{t:'Voltar lance',run:press('playBack'),off:cannot('playBack')},{t:'Dica',run:press('playHint'),off:cannot('playHint')},{t:'Propor empate',run:press('playDraw'),off:cannot('playDraw')},{t:'Desistir da partida',run:()=>{resetResign();press('playResign')()},off:cannot('playResign')},null]:[]),
  playItem('Disputa entre dois motores…',()=>newGame(3)),
  ...(dados?[{t:'Torneio entre motores',run:()=>openCup()}]:[])]],
 ['Análise',[
  {t:'Analisar a partida',run:press('review'),off:cannot('review')},
  {t:'Aprofundar análise',run:onDesk(()=>startReview(null,true)),off:!native||reviewing||$('review').disabled||!report()||path[0].deep},
  {t:'Rever com perguntas',run:onDesk(()=>guide(mySide())),off:locked||reviewing||!!duel||path.length<9||!!puzzle||!!drill||!!quiz||!!trial||!!ending||mode==='play'||!native},
  {t:'Treinar esta posição…',run:press('trainHere'),off:cannot('trainHere')},null,
  {t:'Análise ligada',on:power,run:press('power'),off:cannot('power')},
  ...(dados?[{t:'Análises prontas do Lichess',on:!!cfg.cloud,run:()=>toggleCloud(),off:locked}]:[]),
  {t:'Seguir só a melhor linha',k:'S',on:!!cfg.sequence,run:press('sequence')},
  {t:'Mostrar setas',k:'A',on:!!cfg.arrows,run:()=>{cfg.arrows=!cfg.arrows;put('cfg',cfg);arrowsUI();arrows()}},
  {t:'Setas enquanto os motores jogam…',run:openDuelArrows},
  {t:'Selo do lance no tabuleiro',on:cfg.seal!==false,run:()=>{cfg.seal=cfg.seal===false;put('cfg',cfg);sealUI()}},
  {t:'Gráfico da partida',on:cfg.graph!==false,run:()=>{cfg.graph=cfg.graph===false;put('cfg',cfg);graph()}},
  {t:'Mostrar a ameaça',k:'X',on:!!threat,run:press('threat'),off:cannot('threat')},
  ...(dados?[{t:'O que gente do meu nível jogaria',k:'H',on:!!cfg.crowd,run:onDesk(toggleCrowd),off:locked||isCasa(base)}]:[]),
  {t:'O que foi jogado aqui',k:'B',on:!$('explorer').hidden,run:press('explore'),off:cannot('explore')},
  ...(dados?[{t:'Professor',on:pane==='tutor',run:onDesk(()=>showPane('tutor')),off:locked},{t:'Anotar no diário',on:pane==='diary',run:onDesk(()=>showPane('diary')),off:locked||liveOn()},{t:'Conversa com os motores',on:pane==='wire',run:onDesk(()=>showPane('wire')),off:locked}]:[]),null,
  ...wheelNames.map((t,v)=>({t:'Roda do mouse: '+t.toLowerCase(),radio:true,on:(cfg.wheel||0)===v,run:()=>{cfg.wheel=v;put('cfg',cfg);dropTry();say(['A roda do mouse passa os lances da partida.','A roda do mouse mostra a melhor linha da máquina, sem mudar a partida.','A roda do mouse não mexe no tabuleiro.'][v])}}))]],
 ['Treinar',[
  {t:'Meus erros',run:leaveTrial(()=>train('errors'))},{t:'Repertório de aberturas',run:leaveTrial(()=>train('rep'))},{t:'Tática',run:leaveTrial(()=>train('tactics'))},{t:'Corrida de táticas',run:leaveTrial(()=>startRace()),off:!tactics?.prontas&&!!tactics},{t:'Coordenadas',run:leaveTrial(()=>openCoords())},{t:'Finais básicos',run:leaveTrial(()=>train('endings'))},null,
  {t:'Onde eu perco pontos',run:leaveTrial(openMine)},{t:'Estatísticas',run:leaveTrial(openStats)},{t:'Diário',run:leaveTrial(openDiary)}].filter(i=>dados||!i||['Finais básicos','Coordenadas'].includes(i.t))],
 ['Configurações',[
  {t:'Preferências…',run:()=>$('settings').click()},
  // Cada idioma aparece no próprio nome, para quem não lê o outro.
  {t:ingles?'Português (Brasil)':'English version',run:()=>speak(!ingles),off:locked||liveOn()},
  {t:'Tabuleiro e peças…',k:'T',run:()=>$('appearance').click()},
  ...(dados?[{t:'Motores de análise…',run:()=>openMotors()},{t:'Conta do Lichess…',run:leaveTrial(openBases)},{t:'Professor: conta e chave…',run:()=>tutorKeys()}]:[]),null,
  ...[['Fundo escuro',0],['Fundo claro',1],['Fundo igual ao sistema',2]].map(([t,v])=>({t,radio:true,on:(cfg.tone||0)===v,run:()=>{cfg.tone=v;put('cfg',cfg);theme()}})),null,
  {t:'Tabuleiro 3D',k:'D',on:in3d(),run:()=>set3dOn(!in3d())},
  ...(in3d()&&scene.gl?[{t:'Giro livre, como no FreeCAD',on:free3(),run:()=>{cfg.free3=!free3();put('cfg',cfg);if(!free3())toFront()}},{t:'Perspectiva no 3D',on:!!cfg.persp3,run:()=>lensTo(!cfg.persp3)},{t:'A roda aproxima o tabuleiro girado',on:cfg.wheel3!==false,run:()=>{cfg.wheel3=cfg.wheel3===false;put('cfg',cfg)}},{t:'Vista isométrica',k:'0',run:onDesk(()=>cubeGo('1,-1,1'))},{t:'Vista de cima',k:'2',run:onDesk(()=>cubeGo('0,0,1'))},{t:'Voltar o tabuleiro de frente',off:!askew(),run:onDesk(toFront)}]:[]),
  {t:'Coordenadas no tabuleiro',on:cfg.coords!==false,run:()=>{cfg.coords=cfg.coords===false;put('cfg',cfg);draw()}},
  {t:'Som das peças',k:'M',on:volume()>0,run:toggleSound},
  {t:'Virar o tabuleiro',k:'F',run:onDesk(turn)},
  {t:'Tela cheia',k:'F11',on:!!document.fullscreenElement,run:()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen().catch(()=>say('Use a tecla F11.'))}]],
 ['Ajuda',[
  {t:'Atalhos do teclado',run:showKeys},
  ...(dados?[{t:'Diagnóstico do programa…',run:health}]:[]),
  {t:'Sobre o Seadevil Chess',run:about}]]
]
let menuAt=-1,popped=false
function fillMenu(items,title=''){
 const box=$('menu')
 box.innerHTML=(title?'<b>'+title+'</b>':'')+items.map((m,n)=>m?'<button role="'+(m.on==null?'menuitem':m.radio?'menuitemradio':'menuitemcheckbox')+'"'+(m.on==null?'':' aria-checked="'+m.on+'"')+' tabindex="-1" data-item="'+n+'"'+(m.off?' disabled':'')+(m.bad?' class="harm"':'')+'><i>'+(m.on?m.radio?'•':icon('Check'):'')+'</i><span>'+m.t+'</span>'+(m.k?'<kbd>'+m.k+'</kbd>':'')+'</button>':'<hr>').join('')
 for(const b of box.querySelectorAll('[data-item]')){b.onclick=()=>{closeMenu();items[+b.dataset.item].run()};b.onpointerenter=()=>b.focus({preventScroll:true})}
 box.hidden=false
 return [...box.querySelectorAll('button:not(:disabled)')]
}
function openMenu(i,focus=''){
 const tree=menuTree();i=(i+tree.length)%tree.length
 const head=$('bar').querySelectorAll('[data-menu]')[i],box=$('menu')
 menuAt=i;popped=false
 for(const b of $('bar').querySelectorAll('[data-menu]')){b.setAttribute('aria-expanded',b===head);b.tabIndex=b===head?0:-1}
 box.setAttribute('aria-label',tree[i][0])
 const live=fillMenu(tree[i][1]),r=head.getBoundingClientRect();box.className='';box.style.left=Math.max(4,Math.min(r.left,innerWidth-box.offsetWidth-8))+'px';box.style.top=r.bottom+'px'
 ;(focus==='first'?live[0]:focus==='last'?live.at(-1):head)?.focus({preventScroll:true})
}
// Menu do botão direito, no lugar do ponteiro.
function popMenu(items,x,y,title=''){
 closeMenu()
 const box=$('menu'),live=fillMenu(items,title)
 popped=true;box.className='loose';box.setAttribute('aria-label',title||'Opções')
 box.style.left=Math.max(4,Math.min(x,innerWidth-box.offsetWidth-8))+'px';box.style.top=Math.max(4,Math.min(y,innerHeight-box.offsetHeight-8))+'px'
 live[0]?.focus({preventScroll:true})
}
function closeMenu(back=false){
 if(popped){popped=false;$('menu').hidden=true;return}
 if(menuAt<0)return
 const head=$('bar').querySelectorAll('[data-menu]')[menuAt]
 menuAt=-1;$('menu').hidden=true;head.setAttribute('aria-expanded','false')
 if(back)head.focus();else if(document.activeElement===head)head.blur()
}
function menuKeys(e){
 const heads=[...$('bar').querySelectorAll('[data-menu]')],here=heads.indexOf(document.activeElement),items=[...$('menu').querySelectorAll('button:not(:disabled)')],n=items.indexOf(document.activeElement)
 const act={Escape:()=>closeMenu(true),Tab:()=>closeMenu(),
  ArrowRight:()=>popped?0:menuAt>=0?openMenu(menuAt+1,n>=0?'first':''):heads[(here+1)%heads.length].focus(),ArrowLeft:()=>popped?0:menuAt>=0?openMenu(menuAt-1,n>=0?'first':''):heads.at(here-1).focus(),
  ArrowDown:()=>popped?items[(n+1)%items.length].focus():menuAt<0||n<0?openMenu(menuAt<0?here:menuAt,'first'):items[(n+1)%items.length].focus(),ArrowUp:()=>popped?items.at(n-1).focus():menuAt<0||n<0?openMenu(menuAt<0?here:menuAt,'last'):items.at(n-1).focus(),
  Home:()=>(n>=0?items:heads)[0].focus(),End:()=>(n>=0?items:heads).at(-1).focus()}[e.key]
 // As setas aqui andam pelo menu, não pela partida.
 e.stopPropagation()
 if(act){if(e.key!=='Tab')e.preventDefault();act();return}
 if(e.key.length===1&&n>=0){const k=e.key.toLowerCase(),next=[...items.slice(n+1),...items.slice(0,n+1)].find(b=>b.querySelector('span').textContent.toLowerCase().startsWith(k));if(next){e.preventDefault();next.focus()}}
}
$('bar').onkeydown=$('menu').onkeydown=menuKeys
$('bar').querySelectorAll('[data-menu]').forEach((b,i)=>{
 b.onclick=()=>menuAt===i?closeMenu():openMenu(i)
 // Com um menu aberto, passar o ponteiro troca de menu.
 b.onpointerenter=()=>{if(menuAt>=0&&menuAt!==i)openMenu(i)}
})
document.addEventListener('pointerdown',e=>{if((menuAt>=0||popped)&&!e.target.closest('#menu,#bar'))closeMenu()},true)
globalThis.addEventListener?.('blur',()=>closeMenu())
function showKeys(){
 const rows=[['Percorrer os lances','← →, Roda do mouse'],['Um lance da melhor linha da máquina, sem mudar a partida','Espaço'],['Voltar um lance dessa linha','Shift + Espaço'],['Trocar a roda entre a partida e a máquina','Shift + roda'],['Início e fim da partida','Home, End'],['Mostrar ou esconder as setas','A'],['Alternativas ou sequência da melhor linha','S'],['Ameaça do adversário','X'],['O que já foi jogado na posição','B'],['O que gente do seu nível jogaria','H'],['Desfazer e refazer uma mudança no estudo','Ctrl Z, Ctrl Y'],['Apagar o lance atual e os seguintes','Delete'],['Promover, copiar ou apagar um lance','Botão direito na notação'],['Procurar comando, estudo ou partida','Ctrl K'],['Virar o tabuleiro','F'],['Aparência','T'],['Tabuleiro plano ou 3D','D'],['Ligar e desligar o som','M'],['Colar uma partida ou posição','Ctrl V'],['Voltar ao tabuleiro, pausar a máquina','Esc'],['Próximo exercício','Enter']]
 modal('Atalhos do teclado','<dl class="keys">'+rows.map(([t,k])=>'<div><dt>'+t+'</dt><dd>'+k.split(/(?<!,) (?=\S)|, /).map(x=>'<kbd>'+x+'</kbd>').join(' ')+'</dd></div>').join('')+'</dl><p><b>No tabuleiro 3D:</b> arraste fora das casas para girar. Em qualquer lugar, segure o botão do meio para mover e aperte também o esquerdo para girar em torno daquele ponto; um clique do meio centraliza. A roda aproxima. No cubo, clique em faces, arestas, quinas e setas. As teclas 0 a 6 levam às vistas prontas.</p><p>Arraste com o botão direito para desenhar uma seta. Shift, Ctrl e Alt mudam a cor.</p><p>Enquanto o adversário pensa, faça o seu próximo lance: ele fica azul e sai assim que chegar a sua vez, se ainda for possível. Clique no tabuleiro ou aperte Esc para cancelar. Com Ctrl, a promoção pergunta a peça mesmo que a dama seja automática.</p>')
}
async function copyText(text,box){
 try{await navigator.clipboard.writeText(text);return true}catch{if(!box?.isConnected)return false;box.select();return document.execCommand('copy')}
}
async function health(){
 let d
 try{d=await ask('saude')}catch(e){return say(e.message)}
 modal('Diagnóstico do programa','<p>Se algo falhar, copie este texto e cole na conversa com quem cuida do Seadevil. Ele não traz partidas, conta nem senhas, e nada é enviado sozinho.</p><p>Foi numa partida do Lichess? Mande também o arquivo <b>lichess-partidas.log</b>, da pasta dos dados. Ele guarda lances, relógios e avisos do Lichess, sem nomes nem conversa.</p><textarea readonly id="healthText" class="log">'+esc(d.texto)+'</textarea><div class="pairButtons"><button class="primary" id="healthCopy" data-i="Copy">Copiar</button><button class="secondary" id="healthDir" data-i="FolderOpen">Abrir a pasta dos dados</button></div>')
 $('healthCopy').onclick=async()=>{if(await copyText(d.texto,$('healthText'))&&$('healthCopy'))$('healthCopy').textContent='Copiado'}
 $('healthDir').onclick=()=>ask('pasta').catch(e=>say(e.message))
}
// Tudo num arquivo só: estudos, preferências, treinos e bases. Serve para trocar de computador.
function fullCopy(){
 modal('Guardar cópia completa','<p>O Seadevil junta num arquivo, em Downloads, os estudos, as preferências, o progresso dos treinos e as suas bases de partidas. Guarde esse arquivo fora deste computador.</p><p class="soft">Ficam de fora a conta do Lichess, os motores e o que dá para baixar de novo.</p><div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div><button class="primary" id="copyGo" data-i="Download" data-job>Guardar cópia</button>')
 taskView=end=>{if(end?.fim)closeModal()};drawTask()
 $('copyGo').onclick=()=>run('copia-completa')
}
function restoreCopy(){
 modal('Restaurar cópia completa','<p>Os estudos, preferências e treinos daqui dão lugar aos do arquivo. O que está aqui agora fica guardado antes, em copias, na pasta dos dados. As bases que faltam voltam; as que já existem não mudam.</p><div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div><label>Arquivo Seadevil em .zip<input type="file" id="copyFile" accept=".zip" data-job></label>')
 taskView=()=>{};drawTask()
 $('copyFile').onchange=()=>{const f=$('copyFile').files[0];if(f)sendFile(f,true)}
}
function about(){
 const link=(t,u)=>'<a href="'+u+'" target="_blank" rel="noopener noreferrer">'+t+'</a>'
 modal('Sobre o Seadevil Chess','<div class="about"><img alt="" src="'+(document.querySelector('link[rel=icon]')?.href||'')+'"><div><h3>Seadevil Chess'+(versao?' '+versao:'')+'</h3><p><b>Autor: Diego Ribeiro de Souza</b></p><p>Estudo de xadrez neste computador. A análise não depende da internet.</p></div></div>'+
  '<dl class="keys"><div><dt>Motor de análise</dt><dd>'+esc(native?analystName():'Motor básico da página')+'</dd></div>'+(dados?'<div><dt>Partidas, treino e motores</dt><dd>~/.local/share/gambito</dd></div>':'')+'<div><dt>Estudos e preferências</dt><dd>'+(dados?'~/.local/share/gambito/estudo.sqlite':'Neste navegador')+'</dd></div></dl>'+
  '<details><summary>Créditos e licenças</summary><ul class="credits"><li>Seadevil: © 2026 Diego Ribeiro de Souza. Software livre, sob a '+link('GPL 3','https://www.gnu.org/licenses/gpl-3.0.html')+' ou posterior, sem garantia. Código em '+link('github.com/DiegoRibeirodeSouza/seadevil-chess','https://github.com/DiegoRibeirodeSouza/seadevil-chess')+'. Desenvolvido com o auxílio do Claude e do Codex.</li><li>'+link('Stockfish','https://stockfishchess.org')+' e os outros motores são programas à parte, cada um com a sua licença.</li><li>'+link('Lichess','https://lichess.org')+': partidas de torneios (CC BY-SA 4.0), exercícios e nomes de aberturas (CC0). A divisão da partida em fases vem do '+link('scalachess','https://github.com/lichess-org/scalachess')+' (MIT). O Seadevil não é ligado ao Lichess.</li><li>'+link('chess.js','https://github.com/jhlywa/chess.js')+', de Jeff Hlywa (BSD).</li><li>Peças '+link('Cburnett','https://en.wikipedia.org/wiki/User:Cburnett')+', de Colin M.L. Burnett (GPL 2 ou posterior).</li><li>Peças de outros autores: '+drawnSets.filter(s=>!/Seadevil/.test(s[2])).map(s=>s[0]+', de '+s[2].replace(' · ',' (')+')').join('; ')+'. Os de Merida a Papel vêm do repositório do Lichess.</li><li>Repetição espaçada: '+link('ts-fsrs','https://github.com/open-spaced-repetition/ts-fsrs')+' (MIT).</li><li>Tabelas de finais Syzygy, de Ronald de Man.</li><li>'+link('Maia','https://github.com/CSSLab/maia-chess')+', do CSSLab, Universidade de Toronto (GPL 3).</li><li>Crazyhouse: '+link('Fairy-Stockfish','https://github.com/fairy-stockfish/Fairy-Stockfish')+' (GPL 3), com rede do projeto; '+link('CrazyAra','https://github.com/QueensGambit/CrazyAra')+' (GPL 3), com MXNet (Apache 2.0) e as bibliotecas de cálculo da Intel. Só são baixados quando você pede.</li><li>Ícones '+link('Lucide','https://lucide.dev')+' (ISC). Letras Source Sans e Source Serif, da Adobe (OFL).</li></ul></details>'+
  '<button class="secondary" id="aboutKeys">Atalhos do teclado</button>')
 $('aboutKeys').onclick=showKeys
}
// Um recado que ficou para depois de recarregar a página.
if(readLocal('aviso')){const text=get('aviso','');dropLocal('aviso');setTimeout(()=>say(text),300)}
