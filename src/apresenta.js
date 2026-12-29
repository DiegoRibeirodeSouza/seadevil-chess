// Apresentação do professor: uma sequência de cenas sobre a partida, com lances, setas, casas pintadas e perguntas.
// A IA manda o roteiro inteiro de uma vez, já conferido lance a lance. Quem toca é a tela: a pessoa pausa, volta, avança e pergunta quando quiser.
let film=null
const showPaces=[['Devagar',1.5],['Normal',1],['Rápido',.6]]
const showPace=()=>showPaces[cfg.showPace??1]||showPaces[1]
const squareList=(l,n)=>(l||[]).map(s=>String(s).toLowerCase().replace(/[^a-h1-8]/g,'')).filter(s=>/^([a-h][1-8]){1,2}$/.test(s)).slice(0,n)
const showOn=()=>!!film&&film.root===path[0]
function buildScenes(list){
 if(!Array.isArray(list)||!list.length)throw Error('Mande ao menos uma cena.')
 if(list.length>60)throw Error('São no máximo 60 cenas.')
 let last=inAula()?0:Math.min(at,lastCommon())
 return list.map((c,i)=>{
  try{
   const text=String(c.texto||'').trim().slice(0,900)
   if(!text)throw Error('falta o texto.')
   const ply=c.meio_lance==null?last:plyOf(c);last=ply
   const {b,made}=place({meio_lance:ply,lances:c.lances||[]})
   return {text,ply,moves:made.map(coord),sans:made.map(m=>m.san),arrows:squareList(c.setas,8),strong:squareList(c.casas_fortes,12).filter(s=>s.length===2),weak:squareList(c.casas_fracas,12).filter(s=>s.length===2),ask:!!c.pergunta,fen:b.fen()}
  }catch(e){throw Error('Cena '+(i+1)+': '+e.message)}
 })
}
// As variantes mostradas são passageiras: saem da notação quando a cena termina.
function prune(){
 if(!film)return
 for(const [up,child] of film.loose.reverse())if(!child.kids.length&&up.kids.includes(child)&&!child.note)up.kids.splice(up.kids.indexOf(child),1)
 film.loose=[]
}
function showStep(m){
 const up=path[at];let child=up.kids.find(n=>n.m===m)
 if(!child){child=node(new Chess(g.fen()).move(obj(m)));up.kids.push(child);film.loose.push([up,child])}
 path.length=at+1;path.push(child);film.own=true;go(at+1);film.own=false;stepSound(at-1)
}
function toScene(i,play=film.playing){
 clearTimeout(film.timer)
 const s=film.scenes[i],mine=film
 film.i=i;film.playing=play;film.waiting=false;film.over=false;film.left=[...s.moves];asked=null
 film.own=true
 prune();path=lineFrom(path[0]);lesson={text:s.text,arrows:[],strong:[],weak:[],quiet:s.ask};power=!s.ask
 go(s.ply);film.own=false
 const next=()=>{
  if(film!==mine||!showOn())return
  if(film.left.length){
   showStep(film.left.shift());film.timer=setTimeout(next,950*showPace()[1]);return
  }
  Object.assign(lesson,{node:path[at],arrows:s.arrows,strong:s.strong,weak:s.weak})
  arrows();showUI()
  if(s.ask){asked={node:path[at],fen:g.fen(),reply:null};film.waiting=true;showUI();return showAnswer(mine,i)}
  film.ready=true
  if(film.playing)film.timer=setTimeout(showNext,readTime(s.text))
 }
 film.ready=false
 lesson.node=path[at];showUI()
 film.timer=setTimeout(next,film.left.length?900*showPace()[1]:60)
}
const readTime=t=>Math.max(3200,1200+t.length*62)*showPace()[1]
// A resposta jogada no tabuleiro é conferida na hora, sem esperar a IA. Ela recebe o resultado depois.
async function showAnswer(mine,i){
 const question=asked
 while(film===mine&&film.i===i&&asked===question&&!question.reply)await new Promise(r=>setTimeout(r,200))
 if(film!==mine||film.i!==i||asked!==question||!showOn())return
 const m=question.reply,verdict=await judgeMove(question.fen,m.m).catch(()=>({}))
 if(film!==mine||film.i!==i||asked!==question)return
 film.answers.push({cena:i+1,lance:local(m.san),...verdict})
 film.waiting=false;film.playing=false;film.ready=true
 lesson={...lesson,node:path[at],arrows:[],strong:[],weak:[],quiet:false,text:local(m.san)+': '+(verdict.classificacao||'lance jogado')+'.'+(verdict.classificacao&&verdict.classificacao!=='melhor lance'&&verdict.melhor?'\nO motor prefere '+verdict.melhor+'.':'')+(verdict.resposta_do_adversario?'\nResposta provável: '+verdict.resposta_do_adversario+'.':'')}
 power=true;render();think();showUI()
}
function showNext(){
 if(!showOn())return
 if(film.i<film.scenes.length-1)return toScene(film.i+1)
 clearTimeout(film.timer);film.playing=false;film.over=true;showUI()
}
function showPause(){
 if(!film||film.own)return
 clearTimeout(film.timer);film.playing=false;showUI()
}
function showPlay(){
 if(!showOn())return
 if(film.over)return toScene(0,true)
 if(film.ready&&path[at]===lesson?.node&&!film.left.length){film.playing=true;return showNext()}
 toScene(film.i,true)
}
function endShow(home=true){
 if(!film)return
 clearTimeout(film.timer);const here=showOn(),ply=film.scenes[film.i].ply
 if(here)prune()
 film=null
 if(here&&home&&!live){endLesson();power=true;path=lineFrom(path[0]);go(Math.min(ply,path.length-1))}
 showUI();lessonUI()
}
// Guarda o que foi mostrado: o texto vira anotação do lance, e as variantes entram na notação.
function keepShow(){
 if(!showOn())return
 const {scenes}=film
 endShow()
 const line=lineFrom(path[0]);let n=0
 for(const s of scenes){
  const at0=line[s.ply];let where=at0,text=s.text
  // No último lance da partida, a variante viraria continuação dela. Ali os lances ficam escritos.
  if(s.moves.length&&!at0.kids.length)text+=' ('+s.sans.map(local).join(' ')+')'
  else{const b=onGame(()=>boardAt(s.ply));for(const m of s.moves){const made=b.move(obj(m));let k=where.kids.find(x=>x.m===m);if(!k){k=node(made);where.kids.push(k)}where=k}}
  if(!(where.note||'').includes(text)){where.note=[where.note,text].filter(Boolean).join('\n');n++}
 }
 remember();render();think();say(n===1?'Uma explicação guardada na partida.':n+' explicações guardadas na partida.')
}
function showUI(){
 const on=showOn()&&!live
 $('showBar').hidden=!on
 $('lessonBar').classList.toggle('playing',on);$('desk').classList.toggle('presenting',on)
 $('lessonTitle').textContent=on?film.title:'Recado do professor'
 if(!on)return
 const n=film.scenes.length
 $('showCount').textContent=(film.i+1)+' de '+n
 $('showFill').style.width=(film.i+1)/n*100+'%'
 $('showPlay').innerHTML=icon(film.playing?'Pause':film.over?'RotateCcw':'Play')+(film.playing?'Pausar':film.over?'Rever':film.waiting?'Pular a pergunta':'Continuar')
 $('showBack').disabled=!film.i;$('showOn').disabled=film.i>=n-1
 $('showPace').textContent='Ritmo: '+showPace()[0].toLowerCase()
 $('showAsk').hidden=!dados
 $('showKeep').hidden=!film.over
}
$('showPlay').onclick=()=>{if(film?.waiting){film.playing=true;return showNext()}film?.playing?showPause():showPlay()}
$('showBack').onclick=()=>{if(showOn()&&film.i)toScene(film.i-1)}
$('showOn').onclick=()=>{if(showOn()&&film.i<film.scenes.length-1)toScene(film.i+1)}
$('showPace').onclick=()=>{cfg.showPace=((cfg.showPace??1)+1)%3;put('cfg',cfg);showUI()}
$('showEnd').onclick=()=>endShow()
$('showKeep').onclick=keepShow
$('showAsk').onclick=()=>{showPause();if(pane!=='tutor')showPane('tutor');$('tutorText').focus()}
const showState=()=>showOn()?{titulo:film.title,cena:film.i+1,de:film.scenes.length,estado:film.over?'terminou':film.waiting?'esperando a resposta da pessoa no tabuleiro':film.playing?'tocando':'pausada pela pessoa',texto_da_cena:film.scenes[film.i].text,meio_lance:film.scenes[film.i].ply,respostas:film.answers}:null
Object.assign(lessons,{
 apresentar(d){
  free()
  const scenes=buildScenes(d.cenas)
  cancelReview();stopAuto();closeModal();closePage();endShow(false);endLesson();backToGame(scenes[0].ply)
  film={title:String(d.titulo||'Apresentação').slice(0,80),scenes,i:0,playing:true,root:path[0],loose:[],answers:[],left:[]}
  toScene(0,true)
  return {na_tela:true,cenas:scenes.length,perguntas:scenes.filter(s=>s.ask).length,duracao_aproximada_em_segundos:Math.round(scenes.reduce((t,s)=>t+readTime(s.text)+s.moves.length*950,0)/1000),observacao:'A tela toca sozinha. A pessoa pode pausar, voltar e perguntar. Encerre a sua resposta com uma frase curta, sem repetir o roteiro.'}
 },
 async controlar(d){
  if(live||locked)throw Error(lockText)
  if(!showOn())return {apresentacao:null,observacao:'Não há apresentação aberta.'}
  const a=d.acao||'estado'
  if(a==='pausar')showPause()
  else if(a==='continuar')showPlay()
  else if(a==='encerrar'){const s=showState();endShow();return {encerrada:true,respostas:s.respostas}}
  else if(a==='ir'){const i=d.cena-1;if(!film.scenes[i])throw Error('A apresentação tem '+film.scenes.length+' cenas.');toScene(i,true)}
  else if(a==='esperar'){
   const mine=film,n=film.answers.length,spoke=tutorSpoke,until=performance.now()+Math.max(5,Math.min(50,d.segundos||45))*1000
   while(performance.now()<until&&film===mine&&!film.over&&film.answers.length===n&&tutorSpoke===spoke)await new Promise(r=>setTimeout(r,200))
   if(live||locked)throw Error(lockText)
   if(film!==mine)return {apresentacao:null,observacao:'A pessoa fechou a apresentação.'}
   if(tutorSpoke!==spoke)return {apresentacao:showState(),observacao:'A pessoa escreveu na conversa. Encerre com uma frase curta: a mensagem dela chega em seguida.'}
  }
  return {apresentacao:showState()}
 },
 examinar(d){
  if(locked)throw Error(lockText)
  const {b,made}=place(d)
  return {posicao:b.fen(),vez:cnl(b.turn()),...(made.length?{depois_de:made.map(m=>local(m.san)).join(' ')}:{}),tabuleiro:picture(b),...features(b)}
 },
 roteiro(){
  free()
  return onGame(()=>{
   if(path.length<3)throw Error('Não há partida aberta no tabuleiro.')
   if(!report())throw Error('A partida ainda não foi analisada. Use analisar_partida antes.')
   const tags=path[0].headers||{},list=[]
   for(let i=1;i<path.length;i++){
    const n=path[i],was=path[i-1],kind=verdict(was,n,whiteMoved(i))
    list.push([i,plyLabel(i)+' '+local(n.san),evalText(n.ev),...(kind?[verdictNames[kind].toLowerCase(),'melhor: '+sanLine(boardAt(i-1),was.best||[],6)]:[]),...(n.note?['comentário: '+n.note]:[])].join(' | '))
   }
   const third=[Math.min(path.length-1,20),Math.round((path.length-1)/2),path.length-1],stages=[...new Set(third)].map(i=>({meio_lance:i,...features(boardAt(i))}))
   return {jogadores:{brancas:tags.White||null,pretas:tags.Black||null,resultado:tags.Result||null},abertura:opening()[2],legenda:'meio-lance | lance | avaliação depois dele | julgamento e lance melhor, se houve erro',lances:list,momentos:moments(1),retratos:stages}
  })
 }
})
// ---- Fatos da posição, contados pelo programa: a IA explica a partir deles, sem inventar.
const squareAt=(f,r)=>'abcdefgh'[f]+(r+1)
function features(b){
 const all=[],at=(f,r)=>f<0||f>7||r<0||r>7?undefined:b.get(squareAt(f,r))
 for(let f=0;f<8;f++)for(let r=0;r<8;r++){const p=at(f,r);if(p)all.push({f,r,s:squareAt(f,r),t:p.type,c:p.color})}
 const steps={n:[[1,2],[2,1],[-1,2],[-2,1],[1,-2],[2,-1],[-1,-2],[-2,-1]],b:[[1,1],[1,-1],[-1,1],[-1,-1]],r:[[1,0],[-1,0],[0,1],[0,-1]]}
 steps.q=steps.k=[...steps.b,...steps.r]
 const hits=p=>{
  if(p.t==='p')return [-1,1].map(d=>[p.f+d,p.r+(p.c==='w'?1:-1)]).filter(([f,r])=>f>=0&&f<8&&r>=0&&r<8)
  const out=[]
  for(const [x,y] of steps[p.t])for(let k=1;k<(p.t==='n'||p.t==='k'?2:8);k++){const f=p.f+x*k,r=p.r+y*k,q=at(f,r);if(f<0||f>7||r<0||r>7)break;out.push([f,r]);if(q)break}
  return out
 }
 const reach=new Map();for(const p of all)for(const [f,r] of hits(p)){const s=squareAt(f,r);if(!reach.has(s))reach.set(s,[]);reach.get(s).push(p)}
 const on=(s,c)=>(reach.get(s)||[]).filter(p=>p.c===c),worth={p:1,n:3,b:3.2,r:5,q:9,k:99},letter=p=>p.t==='p'?p.s:local(p.t.toUpperCase()+'a1')[0]+p.s
 const side=c=>{
  const foe=opp(c),mine=all.filter(p=>p.c===c),pawns=mine.filter(p=>p.t==='p'),his=all.filter(p=>p.c===foe&&p.t==='p'),up=c==='w'?1:-1,king=mine.find(p=>p.t==='k'),files=n=>pawns.filter(p=>p.f===n)
  const ahead=(p,r)=>(r-p.r)*up>0,isolated=pawns.filter(p=>!files(p.f-1).length&&!files(p.f+1).length),passed=pawns.filter(p=>!his.some(q=>Math.abs(q.f-p.f)<2&&ahead(p,q.r)))
  const backward=pawns.filter(p=>!isolated.includes(p)&&!passed.includes(p)&&!pawns.some(q=>Math.abs(q.f-p.f)===1&&!ahead(p,q.r))&&his.some(q=>Math.abs(q.f-p.f)===1&&q.r===p.r+2*up))
  // Pendurada: atacada e sem defesa, ou atacada por peça que vale menos.
  const loose=mine.filter(p=>p.t!=='k'&&on(p.s,foe).length&&(!on(p.s,c).length||p.t!=='p'&&Math.min(...on(p.s,foe).map(q=>worth[q.t]))<worth[p.t]-.5))
  // Buraco: casa no próprio campo que nenhum peão da pessoa pode mais defender e que o adversário já alcança.
  const holes=[];for(let f=1;f<7;f++)for(const r of c==='w'?[2,3]:[5,4])if(!pawns.some(q=>Math.abs(q.f-f)===1&&(r-q.r)*up>0)&&on(squareAt(f,r),foe).some(q=>q.t!=='k'))holes.push(squareAt(f,r))
  const shield=king?[-1,0,1].filter(d=>king.f+d>=0&&king.f+d<8&&!pawns.some(p=>p.f===king.f+d&&(p.r-king.r)*up>0&&(p.r-king.r)*up<3)).map(d=>'abcdefgh'[king.f+d]):[]
  const stuck=mine.filter(p=>'nbrq'.includes(p.t)&&!hits(p).some(([f,r])=>at(f,r)?.color!==c&&!on(squareAt(f,r),foe).some(q=>worth[q.t]<worth[p.t])))
  const rows={peoes_isolados:isolated.map(p=>p.s),peoes_dobrados:[...'abcdefgh'].filter((x,i)=>files(i).length>1).map(x=>'coluna '+x),peoes_atrasados:backward.map(p=>p.s),peoes_passados:passed.map(p=>p.s),
   colunas_semiabertas:[...'abcdefgh'].filter((x,i)=>!files(i).length&&his.some(p=>p.f===i)),pecas_atacadas_sem_defesa_suficiente:loose.map(letter),casas_fracas_no_proprio_campo:holes,pecas_sem_casa_segura:stuck.map(letter)}
  return {material:mine.filter(p=>p.t!=='k').reduce((n,p)=>n+Math.floor(worth[p.t]),0),rei:king?.s,colunas_sem_peao_a_frente_do_rei:shield,par_de_bispos:mine.filter(p=>p.t==='b').length>1,...Object.fromEntries(Object.entries(rows).filter(([,v])=>v.length))}
 }
 return {brancas:side('w'),pretas:side('b'),colunas_abertas:[...'abcdefgh'].filter((x,i)=>!all.some(p=>p.t==='p'&&p.f===i))}
}
