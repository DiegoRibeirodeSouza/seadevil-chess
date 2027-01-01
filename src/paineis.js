// Dois painéis que ocupam o lugar da notação, na coluna da direita: a conversa com os motores e o professor.
// Os avisos da partida (relógio, recado do professor, treino) continuam à vista, e o tabuleiro também.
let pane=''
function showPane(name){
 pane=pane===name?'':name
 $('wire').hidden=pane!=='wire';$('tutor').hidden=pane!=='tutor';$('sketch').hidden=pane!=='sketch';$('diary').hidden=pane!=='diary'
 $('diaryBtn').classList.toggle('on',pane==='diary')
 document.querySelector('aside').classList.toggle('talk',!!pane)
 $('lesson').classList.toggle('on',pane==='tutor')
 if(pane==='wire')wireWatch()
 if(pane==='tutor')tutorWatch()
 if(pane==='sketch')sketchDraw()
 if(pane==='diary')deskDiary()
}
const closePane=()=>{if(pane)showPane(pane)}
// O texto novo fica à vista, a não ser que a pessoa tenha rolado para reler. Vale também quando um aviso encolhe o painel.
const pinned={wireLog:true,tutorLog:true}
const pin=id=>{if(pinned[id]&&(id==='wireLog'||tutor.mensagens.length))$(id).scrollTop=$(id).scrollHeight}
for(const id in pinned){
 let tall=0
 $(id).onscroll=()=>{const b=$(id);if(b.clientHeight===tall)pinned[id]=b.scrollHeight-b.scrollTop-b.clientHeight<40}
 if(globalThis.ResizeObserver)new ResizeObserver(()=>{pin(id);tall=$(id).clientHeight}).observe($(id))
}

// ---- Conversa com os motores: o que o Seadevil pede e o que cada motor responde, no protocolo UCI.
let wireRows=[],wireLast=0,wireTimer=0
// Uma explicação curta para quem não conhece o protocolo. Aparece ao parar o ponteiro sobre a linha.
function wireHelp(way,text){
 const [w,a,b]=text.split(' ')
 if(way==='.')return 'O programa do motor terminou.'
 if(way==='>')return {uci:'O Seadevil se apresenta e pede os ajustes disponíveis.',isready:'Está pronto?',ucinewgame:'Começa uma partida nova: o motor esquece a anterior.',stop:'Pare de calcular e diga o melhor lance até aqui.',quit:'Pode fechar.',
  position:'Esta é a posição, com os lances jogados até ela.',setoption:'Muda um ajuste do motor.',go:a==='infinite'?'Calcule até eu mandar parar.':a==='movetime'?'Calcule por '+comma(b/1000)+' s.':a==='nodes'?'Calcule até '+(+b).toLocaleString(lingua)+' posições.':a==='depth'?'Calcule até a profundidade '+b+'.':'Calcule com o tempo do relógio.'}[w]||''
 return {id:'O motor diz quem é.',option:'Um ajuste que o motor aceita.',uciok:'Apresentação terminada.',readyok:'Pronto.',bestmove:'O lance escolhido. Depois de "ponder" vem a resposta que ele espera.',info:/ string /.test(text)?'Recado do motor.':'Andamento do cálculo: profundidade, avaliação do ponto de vista de quem joga (cp são centésimos de peão) e a linha principal (pv).'}[w]||''
}
const wireShown=()=>{const who=$('wireWho').value,calc=$('wireCalc').checked;return wireRows.filter(r=>(!who||r[2]===who)&&(calc||r[3]!=='<'||!r[4].startsWith('info ')||r[4].startsWith('info string')))}
const wireLine=r=>r[1]+' '+r[2]+' '+({'>':'←','<':'→','.':'·'})[r[3]]+' '+r[4]
function wireDraw(){
 const box=$('wireLog'),shown=wireShown().slice(-600)
 const names=[...new Set(wireRows.map(r=>r[2]))].sort(),now=$('wireWho').value
 if($('wireWho').options.length!==names.length+1)$('wireWho').innerHTML='<option value="">Todos os motores</option>'+names.map(n=>'<option'+(n===now?' selected':'')+'>'+esc(n)+'</option>').join('')
 box.innerHTML=shown.map(r=>'<p class="'+({'>':'ask','<':'say','.':'gone'})[r[3]]+'" title="'+esc(wireHelp(r[3],r[4]))+'"><small>'+r[1]+'</small><b>'+esc(r[2])+'</b><span>'+esc(r[4])+'</span></p>').join('')||'<p class="hint">Nenhum motor falou ainda. Ligue a análise.</p>'
 pin('wireLog')
}
async function wireWatch(){
 clearTimeout(wireTimer)
 if(pane!=='wire')return
 try{
  const d=document.hidden?null:await ask('conversa',{desde:wireLast})
  if(pane!=='wire')return
  // Um número menor quer dizer que o programa foi reaberto.
  if(d?.linhas.length){wireRows=wireRows.concat(d.linhas).slice(-4000);wireLast=d.ultima;wireDraw()}else if(!wireRows.length)wireDraw()
  $('wireErr').textContent=''
 }catch(e){$('wireErr').textContent=e.message}
 wireTimer=setTimeout(wireWatch,400)
}
$('wireWho').onchange=$('wireCalc').onchange=()=>{pinned.wireLog=true;wireDraw()}
$('wireClose').onclick=closePane
$('wireCopy').onclick=async()=>{try{await navigator.clipboard.writeText(wireShown().map(wireLine).join('\n'));say('Conversa copiada.')}catch{say('Não foi possível copiar.')}}
$('wireSave').onclick=()=>{
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([wireShown().map(wireLine).join('\n')+'\n'],{type:'text/plain'}));a.download='conversa-com-os-motores.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}

// ---- Professor: o Claude ou o GPT deste computador, com as ferramentas de xadrez do Seadevil.
let tutor={vez:-1,mensagens:[]},tutorTimer=0,tutorSpoke=0
const teachers=[['claude','rapido'],['claude','capaz'],['gpt','rapido'],['gpt','capaz']]
const teacher=()=>teachers[cfg.tutor]||teachers[0]
const services={
 claude:{name:'Claude',app:'Claude Code',plan:'do Claude',help:'https://code.claude.com/docs',keys:'https://platform.claude.com/settings/keys',hint:'sk-ant-…'},
 gpt:{name:'GPT',app:'Codex, da OpenAI',plan:'do ChatGPT',help:'https://developers.openai.com/codex',keys:'https://platform.openai.com/api-keys',hint:'sk-…'}
}
const outside=(url,text)=>'<a href="'+url+'" target="_blank" rel="noopener noreferrer">'+text+'</a>'
// O texto que serve para qualquer outra IA, quando nenhum dos dois está instalado.
function lessonNote(){
 const variants=rows.map((line,i)=>(i+1)+'. '+scoreText(line.score*(g.turn()==='w'?1:-1))+'  '+sanMoves(line.pv))
 return [
 'Seja meu professor de xadrez. Analise a posição abaixo em português. Antes de mostrar a solução, pergunte qual seria meu plano. Depois, compare as variantes, explique as ameaças e mostre um exercício. Confira a legalidade de cada lance.',
 isCasa(base)?'A variante é o crazyhouse: a peça capturada muda de cor, vai para o bolso de quem capturou e pode voltar ao tabuleiro no lugar de um lance (N@f3). Os colchetes da FEN mostram os bolsos.':'',
 'Vez das '+cnl(g.turn())+'. FEN: '+g.fen(),
 'PGN até a posição atual: '+g.pgn(),
 path[at].note?'Meu comentário: '+path[at].note:'',
 commentText({...path[at],note:''}),
 variants.length?'Sugestões de '+(native?analystName():'motor básico do Seadevil')+' (valores positivos favorecem as brancas):\n'+variants.join('\n'):'Sem avaliação disponível.'
 ].filter(Boolean).join('\n\n')
}
function sanMoves(pv){
 const b=new Chess(g.fen()),out=[]
 for(const u of pv){const m=b.move(obj(u));if(!m)break;out.push(m.san)}
 return out.join(' ')
}
function noteModal(){
 const note=lessonNote()
 modal('Estudar com outra IA','<small>Copie e cole na conversa com a IA que você usa.</small><textarea readonly id="note">'+esc(note)+'</textarea><button class="primary" id="copyNote" data-i="Copy">Copiar para a conversa</button>')
 $('copyNote').onclick=async()=>{try{await navigator.clipboard.writeText(note)}catch{if(!$('note'))return;$('note').select();if(!document.execCommand('copy'))return}if($('copyNote'))$('copyNote').textContent='Copiado'}
}
$('lesson').onclick=()=>dados?showPane('tutor'):noteModal()
// O texto chega com negrito e listas simples. O resto aparece como foi escrito.
function tutorText(t){
 let html='',list=false
 for(const raw of esc(t.trim()).split('\n')){
  const l=raw.replace(/^#+\s*/,'').replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/(^|\s)\*([^*\s][^*]*)\*(?=\W|$)/g,'$1<em>$2</em>').trim(),item=l.match(/^(?:[-•]|\d+[.)])\s+(.*)/)
  // "1. e4" é um lance, não o primeiro item de uma lista.
  if(item&&(/^[-•]/.test(l)||!/^(?:<b>)?(?:[a-h][1-8x]|[RDTBCKQN][a-h1-8x]|O-O)/.test(item[1]))){html+=(list?'':'<ul>')+'<li>'+item[1]+'</li>';list=true}
  else{if(list)html+='</ul>';list=false;if(l)html+='<p>'+l+'</p>'}
 }
 return html+(list?'</ul>':'')
}
function tutorAsks(){
 if(puzzle||drill||quiz||ending||deck)return ['Explique a ideia deste exercício, sem dar a resposta']
 if(path.length<3)return ['Veja as minhas estatísticas e monte um treino','Mostre onde eu erro na abertura que mais jogo','Vamos jogar uma partida, e você me ensina','Me ensine uma abertura para o meu nível']
 return ['Apresente esta partida inteira no tabuleiro','Explique esta posição','Quais são as fraquezas de cada lado?','Me faça uma pergunta no tabuleiro',report()?'Qual foi o momento decisivo da partida?':'Onde a partida mudou?']
}
function tutorDraw(){
 const box=$('tutorLog'),none=!tutor.mensagens.length
 const [id]=teacher(),who=services[id],has=tutor.tem?.[id],gone=has?.programa===false
 box.innerHTML=gone?'<div class="tutorNone"><b>Falta instalar o '+who.app+'.</b><p>O professor conversa por ele. Depois de instalar e entrar na sua conta, volte aqui: não é preciso configurar nada no Seadevil.</p><p>'+outside(who.help,'Como instalar')+'</p><button class="secondary" id="tutorOther">Copiar a posição para outra IA</button></div>':
  none?'<div class="tutorNone"><b>Pergunte sobre o que está no tabuleiro.</b><p>O professor vê a posição, confere os cálculos com o motor, desenha setas e pode pedir que você jogue a resposta.</p><div class="tutorAsks">'+tutorAsks().map(t=>'<button class="secondary" type="button">'+t+'</button>').join('')+'</div><small>'+(has?.chave?'As perguntas, a posição e os dados que o professor consultar, como as suas estatísticas, vão para o '+who.name+' com a sua chave de API, cobrada por uso.':'As perguntas, a posição e os dados que o professor consultar, como as suas estatísticas, vão para o '+who.name+' pela sua conta e contam no limite do seu plano '+who.plan+'.')+'</small></div>':
  tutor.mensagens.map(m=>'<div class="talkMsg '+m.de+'">'+(m.de==='pessoa'?'<p>'+esc(m.texto).replace(/\n/g,'<br>')+'</p>':tutorText(m.texto))+'</div>').join('')
 for(const b of box.querySelectorAll('.tutorAsks button'))b.onclick=()=>tutorSend(b.textContent)
 if($('tutorOther'))$('tutorOther').onclick=noteModal
 $('tutorState').hidden=!tutor.pensando;$('tutorDoing').textContent=tutor.fazendo||'Pensando'
 $('tutorForm').hidden=gone;$('tutorNew').hidden=none
 if(none)box.scrollTop=0;else pin('tutorLog')
}
async function tutorWatch(){
 clearTimeout(tutorTimer)
 if(pane!=='tutor'&&!tutor.pensando)return
 try{
  const d=await ask('aula',{desde:tutor.vez})
  if(d.mensagens){tutor=d;tutorDraw()}
  $('tutorErr').textContent=''
 }catch(e){tutor.pensando=false;$('tutorState').hidden=true;$('tutorErr').textContent=e.message;return}
 // Parado, não há o que perguntar ao programa: a conversa só muda quando a pessoa escreve.
 if(tutor.pensando)tutorTimer=setTimeout(tutorWatch,document.hidden?1500:220)
}
async function tutorSend(text){
 text=text.trim();if(!text)return
 // Se o professor esperava um lance no tabuleiro, a mensagem escrita encerra a espera.
 tutorSpoke++;showPause()
 try{
  tutor=await ask('aula-falar',{texto:text,tela:JSON.stringify(lessons.tabuleiro()),servico:teacher()[0],nivel:teacher()[1],onde:diaryContext()})
  $('tutorText').value='';tutorSize();$('tutorErr').textContent=''
  pinned.tutorLog=true;tutorDraw();tutorWatch()
 }catch(e){$('tutorErr').textContent=e.message}
}
const tutorSize=()=>{const t=$('tutorText');t.style.height='42px';t.style.height=t.value?Math.min(120,t.scrollHeight+2)+'px':''}
$('tutorText').oninput=tutorSize
$('tutorText').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();tutorSend($('tutorText').value)}}
$('tutorForm').onsubmit=e=>{e.preventDefault();tutorSend($('tutorText').value)}
$('tutorModel').value=teachers[cfg.tutor]?cfg.tutor:0
$('tutorModel').onchange=()=>{cfg.tutor=+$('tutorModel').value;put('cfg',cfg);tutorDraw()}
// Conta ou chave de cada serviço. A chave digitada vai para o chaveiro do sistema e não volta para a tela.
async function tutorKeys(news=''){
 let d
 try{d=await ask('aula')}catch(e){return say(e.message)}
 tutor=d
 modal('Professor: conta e chave','<p>O professor usa a conta que já está aberta em cada programa. Se você guardar uma chave de API, ele passa a usar a chave, cobrada por uso.</p>'+Object.entries(services).map(([id,s])=>{
  const has=d.tem[id]
  return '<section class="service" data-service="'+id+'"><div><b>'+s.name+'</b><span>'+(!has.programa?'Falta instalar o '+s.app:has.chave?'Usando a sua chave de API':'Usando a conta deste computador')+'</span></div>'+
   (has.programa?'':'<small>A conta e a chave dependem desse programa. '+outside(s.help,'Como instalar')+'</small>')+
   '<form><input type="text" autocomplete="off" spellcheck="false" maxlength="400" placeholder="'+(has.chave?'Trocar a chave':'Chave de API')+' ('+s.hint+')" aria-label="Chave de API do '+s.name+'"><button class="secondary">Guardar</button></form>'+
   (has.chave?'<button class="secondary undo" type="button">Apagar a chave e voltar à conta</button>':'')+'<p class="bad" role="alert"></p><small>'+outside(s.keys,'Criar uma chave do '+s.name)+'</small></section>'
 }).join('')+'<small role="status">'+(news||'A chave fica no chaveiro do sistema, junto das suas outras senhas, e não aparece mais aqui.')+'</small>')
 for(const box of $('modal').querySelectorAll('.service')){
  const id=box.dataset.service,field=box.querySelector('input')
  const save=async chave=>{
   try{
    const r=await ask('aula-chave',{servico:id,chave});field.value='';tutor=r;tutorDraw()
    tutorKeys(!chave?'Chave apagada. O professor voltou à conta.':r.ficou?'Chave guardada no chaveiro do sistema.':'O chaveiro do sistema não respondeu. A chave vale só até você fechar o Seadevil.')
   }catch(e){box.querySelector('.bad').textContent=e.message}
  }
  box.querySelector('form').onsubmit=e=>{e.preventDefault();if(field.value.trim())save(field.value.trim());else field.focus()}
  if(box.querySelector('.undo'))box.querySelector('.undo').onclick=()=>save('')
 }
}
$('tutorKeys').onclick=()=>tutorKeys()
for(const [id,acao] of [['tutorStop','aula-parar'],['tutorNew','aula-nova']])$(id).onclick=async()=>{try{tutor=await ask(acao);tutorDraw()}catch(e){$('tutorErr').textContent=e.message}}
$('tutorClose').onclick=closePane
