const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const source=fs.readFileSync('Gambito.html','utf8').split('<script>')[1].split('</script>')[0]
const storage=new Map(),elements={}
function el(id){
 return elements[id]??={style:{setProperty(k,v){this[k]=v}},classList:{toggle(){}},setAttribute(k,v){this[k]=v},querySelectorAll(){return []},querySelector(){return null},children:[],append(){},showModal(){},close(){},addEventListener(){}}
}
const context=vm.createContext({console,navigator:{language:"pt-BR"},AbortController,Blob,URL,performance,assert,setTimeout:()=>0,clearTimeout(){},clearInterval(){},
 localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},
 document:{getElementById:el,createElement:()=>({}),querySelectorAll(){return []},addEventListener(){},documentElement:el('root')}})
vm.runInContext(source,context)
const run=s=>vm.runInContext(s,context)
run(`
assert.equal(at,8)
assert.equal(g.turn(),'w')
assert.equal((document.getElementById('grid').innerHTML.match(/data-s=/g)||[]).length,64)
assert.equal(opening()[1],'C54')
for(let [name,s] of puzzles){
 const b=new Chess();if(s.includes('/'))assert(b.load(s));else s.split(' ').forEach(m=>assert(b.move(m)))
 assert(!b.raw.illegal(),name+' illegal');const solutions=b.moves().filter(m=>m.endsWith('#'))
 assert(solutions.length,name);console.log(name,solutions)
}
let original=g.fen(),out=pgn()
console.log(out)
readGame(out);assert.equal(g.fen(),original)
go(7);move('d6');assert.equal(path[7].kids.length,2)
const state=snapshot();replace(JSON.parse(JSON.stringify(state)));chooseBranch(8,path[7].kids[0]);assert.equal(original,g.fen())
assert.throws(()=>checkFen('8/8/8/8/8/8/8/8 w - - 0 1'))
setup();assert.equal(g.perft(3),8902)
for(const m of ['e4','a6','e5','d5','exd6'])move(m)
assert(!g.get('d5'))
setup(start,['e4','e5','Nf3','Nc6','Bc4','Bc5','O-O']);assert.equal(g.get('f1').type,'r')
readGame('4k3/P7/8/8/8/8/8/4K3 w - - 0 1');move({from:'a7',to:'a8',promotion:'n'});assert.equal(g.get('a8').type,'n')
readGame('1. f3 e5 2. g4 Qh4#');assert(g.in_checkmate())
setup(start,['Nf3','Nf6','Ng1','Ng8','Nf3','Nf6','Ng1','Ng8']);assert(g.in_threefold_repetition())
demo()
`)
const worker=vm.createContext({performance,self:{},postMessage:data=>{worker.last=data}})
run(`{
 const b=new Chess(),p=b.raw.board[0],knight=b.raw.board[1]
 let reads=0
 Object.defineProperty(b.raw.board,1,{get(){reads++;return knight},configurable:true})
 assert.equal(p.type,'r');assert.equal(b.insufficient_material(),false);assert.equal(reads,0)
 for(const [piece,draw] of [['B',true],['N',true],['P',false],['Q',false],['R',false]]){
  assert.equal(new Chess('4k3/8/8/8/8/8/'+piece+'7/4K3 w - - 0 1').insufficient_material(),draw)
 }
}`)
vm.runInContext(run('workerCode'),worker)
for(let fen of [run('g.fen()'),run('start'),...run("puzzles.map(([name,s])=>{const b=new Chess();if(s.includes('/'))b.load(s);else s.split(' ').forEach(m=>b.move(m));return b.fen()})")]){
 worker.self.onmessage({data:{fen,limit:3,ms:650,depth:5}})
 const {lines,done,depth}=worker.last
 assert(done&&lines?.length);console.log(depth,lines.map(l=>[l.score,...l.pv]))
 context.testFen=fen;context.testLines=lines
 run(`for(const l of testLines){const b=new Chess(testFen);for(const m of l.pv)assert(b.move(obj(m)))}`)
 if(fen!==run('start')&&fen!==run('g.fen()'))assert.equal(lines[0].score,29999)
}
console.log('OK')
run(`{
 const old=native,menu=$('crowd').querySelector
 $('crowd').querySelector=()=>({})
 native=true;cfg.crowd='maia-1100';power=true
 crowdSeen.set(path[at],{id:cfg.crowd,list:[['d2d4',75]]});crowd()
 assert(!$('crowd').hidden);assert.match($('crowd').innerHTML,/75%/)
 onRoom({travado:true})
 assert($('crowd').hidden)
 cfg.crowd='';native=old;$('crowd').querySelector=menu;onRoom({travado:false})
}`)
{
 const engine=vm.createContext({performance,self:{},postMessage:r=>{engine.last=r}})
 vm.runInContext(run('workerCode'),engine)
 engine.self.onmessage({data:{fen:'6k1/5ppp/8/8/8/8/6PP/4R1K1 w - - 99 1',limit:1,ms:500,depth:1}})
 assert.equal(engine.last.lines[0].score,29999);assert.equal(engine.last.lines[0].pv[0],'e1e8')
}
context.engineResult=(()=>{worker.self.onmessage({data:{fen:run('g.fen()'),limit:5,ms:370,depth:4}});return worker.last})()
run(`
rows=engineResult.lines
assert.equal(rows.length,5)
lines(3,true);arrows()
assert.equal(($('arrows').innerHTML.match(/<path/g)||[]).length,3)
$('showArrows').onclick();assert.equal($('arrows').innerHTML,'')
$('showArrows').onclick();cfg.n=5;arrows()
assert.equal(($('arrows').innerHTML.match(/<path/g)||[]).length,5)
turn();assert.equal(sq(0,0),'h1')
$('lesson').onclick()
assert($('dialogBody').innerHTML.includes(g.fen()))
assert($('dialogBody').innerHTML.includes('e4 e5'))
$('save').onclick();$('name').value='Teste';$('commit').onclick()
assert.equal(get('lib',[]).length,1)
setup();replace(get('lib')[0]);assert.equal(at,8)
setup(start,[],{mode:'play',human:'b',power:false});assert(computer());move('e4',true);assert.equal(at,1);assert(!computer())
move('e5');assert(computer());assert.equal(at,2)
setup();select('e2');tryMove('e4');assert.equal(at,1)
assert.equal(g.get('e4').type,'p')
`)
console.log('Setas, estudo, biblioteca e turnos OK')
run(`{
 const before=snapshot(),old=native,send=request,menu=$('crowd').querySelector
 request=()=>()=>{};$('crowd').querySelector=()=>({})
 setup();native=true;cfg.crowd='maia-1100'
 crowdSeen.set(path[at],{id:cfg.crowd,list:[['e2e4',64]]})
 startDuel({type:'fixed',ms:500,delay:100});assert($('crowd').hidden)
 pauseDuel();assert(pausedDuel);assert($('crowd').hidden)
 toAnalysis();assert(!$('crowd').hidden)
 cfg.crowd='';native=old;request=send;$('crowd').querySelector=menu;replace(before)
}`)
run(`{
 const old=openCup,was=cupNow
 let picked
 openCup=(id=12)=>{picked=id}
 cupUI({ativo:true,id:7,feito:4,total:10})
 $('cupPill').onclick()
 assert.equal(picked,7)
 openCup=old;cupUI(was)
}`)
run(`{
 const saved=get('lib',[]),a={...parseStudy('1.e4'),currentId:'1'},b={...parseStudy('1.d4'),currentId:'2'}
 globalThis.confirm=()=>true
 put('lib',[a]);library();put('lib',[b,a]);$('del0').onclick()
 assert.deepEqual(get('lib').map(s=>s.currentId),['2'])
 put('lib',[{...b,gameName:'Atualizado'}]);$('del0').onclick()
 assert.equal(get('lib')[0].gameName,'Atualizado')
 delete globalThis.confirm;put('lib',saved);closePage()
}`)
run(`
const annotated='[Event "Estudo"]\\n[White "Diego"]\\n[Result "1-0"]\\n\\n{Antes} 1.e4! {A ideia [%cal Ge2e4,Rc1g5] [%csl Bd4]} (1.d4 d5 (1...Nf6 $5 {Índia}) 2.c4) 1...e5 (1...c5 {Siciliana}) 2.Nf3 $12 Nc6 1-0'
readGame(annotated)
assert.equal(at,4);assert.equal(path[1].drawings.e2e4,'G');assert.equal(path[1].drawings.d4d4,'B')
assert.equal(path[0].kids[1].kids[1].note,'Índia')
assert.equal(symbols(path[1]),'!')
assert.equal(path[0].headers.White,'Diego')
let back=pgn()
console.log(back)
readGame(back);assert.equal(pgn(),back)
assert.equal(path[0].kids[1].kids[0].kids[0].san,'c4')
go(1);setDrawing('f1','c4','Y');go(2);go(1)
assert.equal(path[at].drawings.f1c4,'Y')
assert(pgn().includes('Yf1c4'))
const posBefore=g.fen()
for(let bad of ['1. e4 (1. d4','1. e4 (1. e5) *','1. e4 {sem fechamento','1. e4 e5 1-0 1.d4 *'])assert.throws(()=>readGame(bad))
assert.equal(g.fen(),posBefore)
showPV(['c7c5','g1f3']);assert.equal(g.fen(),posBefore)
$('pvNext').onclick();assert.equal($('pvIndex').textContent,'1 / 2')
$('insertPV').onclick();assert.equal(path[2].san,'c5');assert.equal(path[3].san,'Nf3')
assert.equal(path[1].kids.length,2);assert.equal(path[1].kids[0].san,'e5')
assert.equal(path[2].note,'Siciliana');assert.equal(at,1)
historyUI();assert.equal(listed.length,parents.length);jump(path[1].kids[0]);assert.equal(at,2);assert.equal(path[2].san,'e5');jump(path[0].kids[0]);assert.equal(at,1)
$('noteBtn').onclick();$('noteText').value='Meu plano';$('glyph').value='3';$('keepNote').onclick()
assert.equal(path[1].note,'Meu plano');assert.equal(symbols(path[1]),'!!')
readGame(pgn());assert.equal(path[1].note,'Meu plano');assert.equal(path[1].drawings.f1c4,'Y')
readGame('[SetUp "1"]\\n[FEN "4k3/8/8/8/8/8/8/4K2R b K - 0 27"]\\n\\n27... Kd7 (27... Kf8) 28. O-O *')
assert(pgn().includes('27...'));assert.equal(path[1].san,'Kd7')
readGame(pgn());assert.equal(path[0].kids[1].san,'Kf8')
`)
console.log('PGN anotado, subvariantes, cores, FEN e exploração OK')
run(`{
 const before=snapshot(),fen='7k/8/8/8/8/8/8/K2R4 w - - 99 53'
 openEditor();$('edFen').setSelectionRange=()=>{}
 $('edFen').value=fen;$('edFen').oninput();$('edGo').onclick()
 assert.equal(g.fen(),fen)
 move('Rd2');assert.match(ended,/50 lances/)
 replace(before)
}`)
run(`{
 const saved=get('lib',[]),a=parseStudy('[White "Ana"] 1.e4 {[%cal Ge2e4]} *')
 put('lib',[a])
 for(const text of ['[White "Bia"] 1.e4 {[%cal Ge2e4]} *','[White "Ana"] 1.e4 {[%cal Re2e4]} *']){
  const copy=JSON.stringify({app:'gambito',lib:[parseStudy(text)]})
  assert.equal(restoreBackup(copy),1);assert.equal(restoreBackup(copy),0)
 }
 assert.equal(get('lib').length,3);put('lib',saved)
}`)
run(`
demo()
rows=[{pv:['d2d4','e5d4','c3d4'],score:22}]
cfg.n=3;cfg.arrows=true;cfg.sequence=false
$('sequence').onclick()
assert.equal(($('arrows').innerHTML.match(/<text/g)||[]).length,3)
$('sequence').onclick();assert.equal(($('arrows').innerHTML.match(/<path/g)||[]).length,1)
const prevData=snapshot()
delete prevData.root.headers
replace(JSON.parse(JSON.stringify(prevData)))
assert.equal(at,8)
`)
console.log('Setas consecutivas e sessão anterior OK')
run(`{
 const old=request,localEngine=native
 demo();native=true;request=()=>()=>{}
 const item=()=>menuTree().find(m=>m[0]==='Análise')[1].find(m=>m?.t==='Rever com perguntas')
 assert(!item().off);item().run()
 assert(reviewing);assert.equal(typeof afterReview,'function');assert(item().off)
 cancelReview();native=localEngine;request=old;demo()
}`)
run(`{
 const write=localStorage.setItem,send=ask
 let calls=0
 ask=async()=>{calls++}
 localStorage.setItem=()=>{throw Error('QuotaExceededError')}
 freshUI('0.18');$('freshNow').onclick()
 localStorage.setItem=write;ask=send
 assert.equal(calls,0);assert.equal($('fresh').hidden,false)
 fresh='';$('fresh').hidden=true
}`)
// Control timers and engine replies to check continuous self-play deterministically.
run(`{
 const old=ed,query=document.querySelector,nav=globalThis.navigator,copy=copyBoard
 let copied='',svg=''
 document.querySelector=()=>null
 globalThis.navigator={clipboard:{writeText:s=>{copied=s}}}
 copyBoard=()=>{svg=boardSvg()}
 const fen='4k3/8/8/8/8/8/8/4K2R b - - 0 1'
 openEditor(fen)
 const menu=menuTree().find(m=>m[0]==='Arquivo')[1]
 menu.find(m=>m?.t==='Copiar posição (FEN)').run()
 assert.equal(copied,fen);assert.equal(view,'editor')
 menu.find(m=>m?.t==='Copiar imagem do tabuleiro').run()
 assert.equal((svg.match(/data-set=/g)||[]).length,3)
 assert.equal(view,'editor')
 document.querySelector=query;globalThis.navigator=nav;copyBoard=copy;ed=old;closePage()
}`)
context.actualSearch=(fen)=>{
 worker.self.onmessage({data:{fen,limit:1,ms:110,depth:3}})
 return worker.last
}
run(`
const realRequest=request,realTimer=setTimeout
const waitList=[]
let sideCalls=[],fakeMoves=[]
setTimeout=(fn,ms)=>{if(ms===380)waitList.push(fn);return waitList.length}
request=(fen,ms,n,cb,skill,idx,isDuel)=>{
 if(isDuel){
  assert.equal(skill,3);assert.equal(n,1);assert.equal(ms,1000)
  sideCalls.push(fen.split(' ')[1])
  const m=fakeMoves.shift()
  cb(m?{done:true,depth:12,best:m,lines:[{pv:[m],score:13}]}:actualSearch(fen))
 }
 return ()=>{}
}
setup(start,['e4','e5','Nf3','Nc6'])
go(1)
fakeMoves=['c7c5','g1f3','d7d6','d2d4']
startDuel()
assert(duel);assert.equal(at,1)
waitList.shift()();waitList.shift()();waitList.shift()()
assert.equal(at,4);assert.deepEqual(sideCalls,['b','w','b','w'])
assert.equal(path[1].kids.length,2)
assert.equal(path[1].kids[0].san,'e5')
assert.equal(path[2].san,'c5')
pauseDuel();const frozen=g.fen();waitList.shift()()
assert.equal(frozen,g.fen());assert(!duel);assert(pausedDuel)
$('takeOver').onclick();assert.equal(human,'w');assert.equal(mode,'play')
setup(start,['f3','e5','g4'])
startDuel();waitList.shift()()
assert(g.in_checkmate());assert(!duel);assert.equal(path[4].san,'Qh4#')
setup(start,['Nf3','Nf6','Ng1','Ng8','Nf3','Nf6','Ng1'])
fakeMoves=['f6g8'];startDuel();waitList.shift()()
assert(g.in_threefold_repetition());assert(!duel)
setup();startDuel();waitList.shift()();waitList.shift()()
assert.equal(at,2);assert.equal(g.turn(),'w');pauseDuel()
request=realRequest;setTimeout=realTimer
`)
console.log('Máquina nos dois lados, histórico, retomada humana, mate e empate OK')
run(`{
 const saved=snapshot()
 readGame('1.e4 e5 2.Nf3 *')
 live={id:'teste',over:'',sending:'g1f3'}
 const j={id:'teste',lances:['e2e4','e7e5']}
 syncLive(j);assert.equal(at,3)
 syncLive({...j,fim:'Pretas vencem por tempo',venceu:'b'})
 assert.equal(at,2);assert.equal(get('session').choices.length,2)
 assert(!pgn().includes('Nf3'));assert(pgn().endsWith('0-1'))
 live=null;replace(saved)
}`)
// Simulate a monotonic clock, independent of repaint cadence and OS load.
let simTime=0
context.performance={now:()=>simTime}
context.advance=ms=>{simTime+=ms}
context.setInterval=()=>1
for(const id of ['moveSecs','whiteMin','whiteInc','blackMin','blackInc']){
 el(id).checkValidity=()=>true;el(id).focus=()=>{}
}
for(const id of ['side','skill','games','pos','skillKind','skillStyle'])el(id).parentElement={}
run(`
const fast={type:'clock',w:180000,b:60000,winc:2000,binc:1000,delay:2000}
const timeRead=bindTimes('duel',{type:'fixed',ms:1000,delay:380})
assert.equal(timeRead().ms,1000)
$('fix7').onclick();assert.equal(timeRead().ms,60000)
$('moveSecs').value='0';assert.equal(timeRead(),null)
$('tcClock').onclick();$('preset2').onclick()
assert.equal(timeRead().w,180000);assert.equal(timeRead().binc,2000)
$('splitTimes').checked=true;$('splitTimes').onchange()
$('blackMin').value='1';$('blackInc').value='1';$('watchDelay').value='2000'
assert.deepEqual(timeRead(),fast)
setup(start,[],{power:false,timing:fast})
assert.equal(matchClock.turn,'w')
advance(1700)
assert.equal(readBalances().w,178300);assert.equal(readBalances().b,60000)
move('e4');assert.equal(matchClock.turn,'b');assert.equal(readBalances().w,180300)
assert.deepEqual(uciBalances(),{wtime:180300,btime:60000,winc:2000,binc:1000})
advance(3100);pauseClock();advance(50000)
assert.equal(readBalances().b,56900)
move('e5');assert.equal(at,1)
resumeClock();advance(400);move('e5');assert.equal(readBalances().b,57500)
assert(pgn().includes('WhiteTimeControl "180+2"'));assert(pgn().includes('BlackTimeControl "60+1"'))
assert(pgn().includes('[%clk 0:00:58]'))
const frozenSession=snapshot()
replace(JSON.parse(JSON.stringify(frozenSession)))
advance(50000);assert.equal(matchClock.paused,true);assert.equal(readBalances().w,180300)
resumeClock();advance(180300);move('Nf3')
assert.equal(at,2);assert.equal(ended,'Pretas vencem por tempo')
assert(pgn().includes('[Result "0-1"]'));assert(pgn().includes('time forfeit'))
setup('4k3/P7/8/8/8/8/8/4K3 w - - 0 1',[],{power:false,timing:fast})
select('a7');tryMove('a8');advance(1500);$('promq').onclick()
assert.equal(g.get('a8').type,'q')
assert.equal(readBalances().w,180500)
setup('7k/8/8/8/8/8/8/R3K3 w - - 0 1',[],{power:false,timing:fast})
advance(200000);clockTick();assert(ended.startsWith('Empate'))
setup(start,['e4','c5'],{power:false});go(1)
const delayed=[],replies=[]
setTimeout=(fn,ms)=>{if(ms===2000)delayed.push(fn);return 777}
request=(fen,ms,n,cb,skill,i,isDuel)=>{if(isDuel)replies.push(cb);return ()=>{}}
startDuel(fast)
assert.equal(matchClock.turn,'b')
advance(500)
replies.shift()({done:true,depth:4,lines:[{pv:['e7e5'],score:1}]})
advance(2000)
assert.equal(readBalances().b,59500)
delayed.shift()()
assert.equal(at,2);assert.equal(readBalances().b,60500);assert.equal(matchClock.turn,'w')
assert.equal(path[1].kids[0].san,'c5')
advance(1000);pauseDuel();advance(9000)
assert.equal(readBalances().w,179000)
replies.shift()({done:true,depth:6,lines:[{pv:['g1f3'],score:2}]})
assert.equal(delayed.length,0)
$('duel').onclick();assert(duel);assert.equal(readBalances().w,179000)
advance(180000);clockTick();assert(!duel);assert(ended.includes('tempo'))
assert.equal(at,2);assert.equal(path[1].kids[0].san,'c5')
setup()
$('duel').onclick();assert(!duel)
$('tcClock').onclick();$('preset6').onclick();$('launchDuel').onclick()
assert(duel);assert.equal(matchClock.spec.w,900000);assert.equal(matchClock.spec.winc,10000)
pauseDuel();$('takeOver').onclick()
assert.equal(matchClock.owner,'human');assert.equal(matchClock.paused,false)
assert.equal(mode,'play');assert.equal(human,'w')
advance(2500);move('d4');assert.equal(readBalances().w,907500);assert.equal(matchClock.turn,'b')
setup()
$('kind').value='1';$('pos').value='0';$('skill').value='2'
newGame();$('tcClock').onclick();$('preset2').onclick();$('begin').onclick()
assert.equal(matchClock.spec.w,180000);assert(!computer())
assert(pgn().includes('TimeControl "180+2"'))
move('e4');assert(!computer())
nav(0);assert.equal(matchClock,null)
request=realRequest;setTimeout=realTimer
`)
console.log('Tempos personalizados, relógios, incremento, pausa, expiração, PGN e interface simulada OK')
run(`{
 const box=$('lobbyErr'),old=box.closest
 let open=false
 box.closest=s=>!open&&s.includes('dialog:not([open])')?$('modal'):null
 $('toast').textContent=''
 fail(Error('Falha ao entrar'),'lobbyErr')
 assert.equal($('toast').textContent,'Falha ao entrar')
 open=true;fail(Error('Tente novamente'),'lobbyErr')
 assert.equal(box.textContent,'Tente novamente');box.closest=old
}`)
run(`{
 for(const id of ['side','skill','games','pos','skillKind','skillStyle'])$(id).parentElement={}
 const actions=()=>menuTree().find(m=>m[0]==='Jogar')[1].filter(m=>m&&/^(Nova partida|Disputa entre|Jogar no Lichess)/.test(m.t))
 const old=actions()
 live={id:'teste',over:''};locked=true
 $('dialogTitle').textContent=''
 old.find(m=>m.t.startsWith('Disputa')).run()
 assert.equal($('dialogTitle').textContent,'')
 assert(actions().every(m=>m.off))
 live=null;locked=false;assert(actions().every(m=>!m.off))
}`)
run(`{
 const b=new Chess('6k1/5ppp/8/8/8/8/6PP/4R1K1 w - - 99 1')
 b.in_draw=()=>assert.fail('O histórico já foi percorrido')
 assert.equal(result(b),'')
 assert(b.move('Ra1'));assert.equal(result(b),'Empate · 50 lances')
 b.undo();assert(b.move('Re8#'));assert(result(b).startsWith('Mate'))
}`)

// Andar pelo atalho dá a mesma posição que refazer a partida do início.
run(`
{
 readGame('1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 (3... Nf6 4. d3 Be7 5. O-O O-O) 4. O-O Nf6 5. d3 d5 6. exd5 Nxd5 7. Re1 O-O *')
 let x=5
 const same=()=>{const b=boardAt(at);assert.equal(g.fen(),b.fen());assert.equal(g.history().join(),b.history().join())}
 for(let i=0;i<300;i++){
  x=(x*73+41)%1009
  if(x%7===0&&path[5]?.kids.length)chooseBranch(6,path[5].kids[x%path[5].kids.length])
  else if(x%11===0&&!ended){const l=g.moves();move(l[x%l.length])}
  else go(x%path.length)
  same()
 }
 setup(start,['Nf3','Nf6','Ng1','Ng8','Nf3','Nf6','Ng1','Ng8']);go(4);assert.equal(ended,'');go(8);assert.equal(ended,'Empate por repetição')
 demo();same()
}
`)
console.log('Atalho de navegação idêntico ao cálculo completo OK')
{
 const pending=[],calls=[],a={},b={}
 const c=vm.createContext({AbortController,clearTimeout(){},setTimeout:f=>calls.push(f),isCasa:()=>false,base:'',cfg:{crowd:'maia-1100'},native:true,power:true,locked:false,mode:'analysis',
  live:null,duel:null,series:null,pausedDuel:false,puzzle:null,drill:null,quiz:null,ending:null,trial:null,matchClock:null,reviewing:false,view:'',ended:'',dados:false,
  bridge:'teste',base:'inicio',path:[a,b],at:0,g:{fen:()=>'teste'},fetch:(url,o)=>new Promise(ok=>pending.push({ok,signal:o.signal}))})
 vm.runInContext(fs.readFileSync('src/gente.js','utf8')+'\ncrowdUI=()=>{}',c)
 ;(async()=>{
  c.crowd();const first=calls.shift()()
  c.at=1;c.crowd();c.at=0;c.crowd()
  const last=calls.pop()()
  pending[1].ok({json:async()=>({chances:{e2e4:90}})});await last
  pending[0].ok({json:async()=>({chances:{d2d4:80}})});await first
  assert.equal(vm.runInContext('crowdSeen.get(path[0]).list[0][0]',c),'e2e4')
  assert(pending[0].signal.aborted)
 })().catch(e=>{console.error(e);process.exitCode=1})
}
{
 const pending=[],shown=[]
 const ctx=vm.createContext({$:()=>({}),dados:true,view:'torneio',path:[{}],at:0,locked:false,liveOn:()=>false,busyLive:()=>false,
  clearTimeout(){},loadMotors:async()=>{},ask:()=>new Promise((ok,fail)=>pending.push({ok,fail})),page:()=>shown.push('erro'),esc:String,shown})
 vm.runInContext(fs.readFileSync('src/torneio.js','utf8')+'\ndrawCup=()=>shown.push(cupId)',ctx)
 ;(async()=>{
  const a=ctx.openCup(1),b=ctx.openCup(2)
  pending[1].ok({torneio:{id:2}});await b
  pending[0].ok({torneio:{id:1}});await a
  assert.deepEqual(shown,[2])
  const c=ctx.openCup(3);ctx.view='';pending[2].ok({torneio:{id:3}});await c
  const d=ctx.openCup(4);ctx.locked=true;pending[3].fail(Error('Lichess'));await d
  assert.deepEqual(shown,[2])
 })().catch(e=>{console.error(e);process.exitCode=1})
}
run(`{
 const loop='Nf6 Nf3 Ng8 Ng1 Nf6 Nf3 Ng8 Ng1'.split(' ')
 setup(start,['e4',...loop])
 assert.equal(ended,'Empate por repetição')
 assert.equal(g.fen(),boardAt(at).fen())
 setup(start,['e4','a6','e5','d5','Nf3','Nf6','Ng1','Ng8','Nf3','Nf6','Ng1','Ng8'])
 assert.equal(ended,'')
 readGame('1.Nf3 Nf6 2.Ng1 Ng8 3.Nf3 Nf6 4.Ng1 Ng8 5.e4 1-0')
 assert.equal(ended,'');assert(pgn().endsWith('1-0'))
 demo()
}`)
// Treino: árvore isolada, uma linha por tentativa e retorno sem alterações.
for(const id of ['trialLevel'])el(id).parentElement={}
run(`
{
 const realRequest=request,realTimer=setTimeout,asked=[]
 let cancelled=0
 setTimeout=()=>777
 request=(fen,ms,n,cb,skill)=>{asked.push({fen,skill,cb});return ()=>{cancelled++}}
 readGame('1. e4 {Centro} e5 2. Nf3 (2. f4 {Gambito}) 2... Nc6 3. Bb5 a6 *')
 go(3);path[3].note='Minha nota';path[3].drawings={f3e5:'G'};flip=true;currentId='abc';gameName='Estudo';remember()
 const before=JSON.stringify(snapshot()),text=pgn(),fen=g.fen()
 asked.length=0
 // Pretas na vez e usuário de brancas: a máquina lança primeiro.
 startTrial('w',{type:'none'},2)
 assert.equal(JSON.stringify(get('session')),before)
 assert(computer());assert.equal(asked.at(-1).skill,2);assert.equal(flip,false);assert.equal(currentId,'')
 assert.equal(path[1].note,undefined);assert.equal($('arrows').innerHTML,'');assert.equal(rows.length,0)
 move('d6');assert.equal(at,3)
 const late=asked.at(-1).cb
 startTrial('b',{type:'none'},2)
 assert.equal(trial.attempts.length,0);assert(!computer());assert.equal(g.fen(),fen);assert(flip)
 move('Nf6');assert(computer());assert.equal(asked.at(-1).skill,2)
 asked.at(-1).cb({done:true,lines:[{pv:['f3e5'],score:30}]})
 assert.equal(path.at(-1).san,'Nxe5')
 // Voltar e jogar outro lance preserva a linha anterior como tentativa própria.
 go(0);assert.equal(at,3)
 move('d6');assert.equal(trial.attempts.length,1)
 assert.deepEqual(trial.attempts[0].moves,['g8f6','f3e5'])
 assert.equal(path[3].kids.length,1)
 // Reabrir o programa no meio da tentativa.
 const saved=JSON.parse(JSON.stringify(get('trial')))
 assert.equal(saved.current.at,4);assert.equal(JSON.stringify(saved.origin),before)
 trial=saved;replace(saved.current,true)
 assert.equal(path[4].san,'d6');assert.equal(trial.attempts.length,1)
 startTrial('both',{type:'fixed',ms:1000,delay:380},2)
 assert.equal(trial.attempts.length,2);assert(duel);assert.equal(asked.at(-1).skill,3)
 pauseDuel();$('takeOver').onclick();assert.equal(trial.side,'b');assert.equal(human,'b')
 move('Nc6');reviewTrials()
 assert($('dialogBody').innerHTML.includes('Continuação original'))
 assert(!$('endTrial').disabled)
 // Sair sem marcar nada devolve o estudo idêntico.
 const copy=JSON.stringify(trial)
 finishTrial()
 assert.equal(trial,null);assert.equal(JSON.stringify(snapshot()),before);assert.equal(pgn(),text)
 assert.equal(get('trial',null),null)
 // Guardar inclui só a tentativa escolhida, depois da linha original.
 trial=JSON.parse(copy);replace(trial.origin,true)
 finishTrial([trial.attempts[0]])
 assert.equal(at,3);assert(flip);assert.equal(currentId,'abc')
 assert.deepEqual(path[3].kids.map(n=>n.san),['Nc6','Nf6'])
 assert.deepEqual(path.slice(4).map(n=>n.san),['Nc6','Bb5','a6'])
 assert.equal(path[3].note,'Minha nota')
 const kept=pgn();assert(kept.includes('Treino · Você de pretas'))
 readGame(kept);assert.equal(pgn(),kept)
 // Relógio: tempo esgotado encerra a tentativa e entra na comparação.
 readGame('4k3/8/8/8/8/8/4p3/R3K3 b Q - 3 40');go(0)
 startTrial('b',{type:'clock',w:60000,b:60000,winc:0,binc:0},1)
 assert.equal(matchClock.turn,'b');move('Kd7');assert(computer())
 advance(61000);clockTick();assert(ended.includes('tempo'))
 assert.equal(trialLine().result,'Tempo esgotado · 0-1')
 startTrial('w',{type:'none'},1);assert.equal(matchClock,null);assert(computer())
 assert.equal(g.fen(),'4k3/8/8/8/8/8/4p3/R3K3 b Q - 3 40')
 // Abrir outro estudo encerra o treino sem herdar nada dele.
 demo();assert.equal(trial,null);assert.equal(get('trial',null),null);assert.equal(get('session').choices.length,8)
 request=realRequest;setTimeout=realTimer
}
`)
console.log('Treino da posição, tentativas, troca de lado, retorno, reabertura e relógio OK')
{
 const store=new Map(),localStorage={getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)}
 const tab=()=>vm.createContext({assert,console,navigator:{language:'pt-BR'},Blob,URL,URLSearchParams,AbortController,performance,localStorage,
  document:{...context.document,getElementById:id=>el('file-'+id)},location:{search:'?abrir=1'},history:{replaceState(){}},
  addEventListener(){},setTimeout:()=>0,clearTimeout(){},clearInterval(){},
  fetch:url=>url==='/dados'?Promise.resolve({ok:true,json:()=>({texto:'1.d4'})}):new Promise(()=>{})})
 const one=tab(),two=tab()
 vm.runInContext(source,one)
 vm.runInContext("setup();startTrial('w',{type:'none'},1);move('e4')",one)
 const saved=store.get('gambito1.trial')
 vm.runInContext(source.replace('const dados=""','const dados="teste"'),two)
 setImmediate(()=>{
  assert.equal(store.get('gambito1.trial'),saved)
  assert.equal(vm.runInContext('path[1].m',two),'e2e4')
  assert.match(el('file-toast').textContent,/treino/)
 })
}
run(`{
 const original=study,send=ask
 ask=async()=>({})
 study={linhas:[{nome:'Teste',cor:'w',lances:['e2e4','e7e5','g1f3']}],cartoes:{}}
 startRep('w',true);runLine();$('quizShow').onclick()
 assert.equal(at,1);assert($('quizShow').disabled);assert($('quizHint').disabled)
 move('c5');assert.equal(at,1)
 runLine();runLine();assert.equal(at,2);assert.equal(quiz.state,'find')
 quitQuiz();study=original;ask=send
}`)

run(`
{
 const unique=new Set()
 for(let i=0;i<pieceSets.length;i++)for(const color of 'wb')for(const type of 'pnbrqk'){
  const svg=piece(type,color,i)
  assert(svg.startsWith('<svg data-set="'+i+'"'))
  assert(svg.endsWith('</svg>')&&!svg.includes('undefined'))
  unique.add(svg.replace('data-set="'+i+'"',''))
 }
 assert.equal(unique.size,pieceSets.length*12)
 for(let theme=0;theme<4;theme++){
  const old=cleanLook({theme})
  assert.equal(old.theme,theme);assert.equal(old.pieceStyle,0)
 }
 assert.deepEqual(cleanLook({theme:99,pieceStyle:'3',light:'red',dark:25,pieceSize:-2}),cleanLook({}))
 setup();move('e4');turn()
 const fen=g.fen(),boardBefore=$('grid').innerHTML,settings=JSON.stringify(cfg)
 $('appearance').onclick()
 assert.equal($('lookBoard').innerHTML.split('class="sq').length,65)
 const current=$('lookBoard').innerHTML
 $('lookPosition').value='start';$('lookPosition').onchange()
 assert.notEqual($('lookBoard').innerHTML,current)
 for(let i=0;i<palettes.length;i++){
  $('boardOpt'+i).onclick()
  assert.equal($('looks').style['--light'],palettes[i][1])
  assert.equal($('looks').style['--dark'],palettes[i][2])
  for(let j=0;j<pieceSets.length;j++){
   $('setOpt'+j).onclick()
   assert.equal($('setOpt'+j)['aria-pressed'],'true')
   assert.equal($('lookBoard').innerHTML.split('data-set="'+j+'"').length,33)
  }
 }
 $('close').onclick()
 assert.equal($('grid').innerHTML,boardBefore)
 assert.equal(JSON.stringify(cfg),settings)
 openAppearance()
 $('tintLight').value=$('tintDark').value;$('tintLight').oninput()
 assert($('saveLook').disabled);assert(!$('tintWarning').hidden)
 $('tintLight').value='#fedcba';$('tintDark').value='#323232';$('tintDark').oninput()
 assert(!$('saveLook').disabled)
 $('swapTints').onclick();$('boardOpt3').onclick();$('boardOpt12').onclick()
 assert.equal($('tintLight').value,'#323232')
 $('setOpt1').onclick()
 $('pieceScale').value=85;$('pieceScale').oninput()
 $('pieceShadows').checked=false;$('pieceShadows').onchange()
 $('saveLook').onclick()
 assert.equal(g.fen(),fen);assert.equal(at,1);assert(flip)
 assert.equal(document.documentElement.style['--piece-size'],'85%')
 assert.equal(document.documentElement.style['--light'],'#323232')
 assert.equal(document.documentElement.style['--ink-light'],'#ffffff')
 assert.equal(cfg.shadows,false)
 assert.equal($('grid').innerHTML.split('data-set="1"').length,33)
 assert.equal($('top').innerHTML.includes('black'),!flip)
 assert($('opening').innerHTML.length>0)
 assert.deepEqual(cleanLook(get('cfg',{})),cleanLook(cfg))
}
`)
// Start a fresh app with the same local storage.
const next=vm.createContext({navigator:{language:'pt-BR'},navigator:{language:'pt-BR'},console,AbortController,Blob,URL,performance,
 setTimeout:()=>0,clearTimeout(){},clearInterval(){},document:context.document,localStorage:context.localStorage})
vm.runInContext(source,next)
assert.equal(vm.runInContext('cfg.theme',next),12)
assert.equal(vm.runInContext('cfg.pieceStyle',next),1)
assert.equal(el('root').style['--dark'],'#fedcba')
run(`
openAppearance();$('defaultLook').onclick();$('saveLook').onclick()
assert.deepEqual(cleanLook(get('cfg',{})),cleanLook({}))
`)
console.log('Aparência OK · 12 desenhos por conjunto, personalização, cancelamento, persistência e restauração')
run(`{
 const old=cfg.coords,query=document.querySelector
 document.querySelector=()=>null
 cfg.coords=false;assert(!boardSvg().includes('<text '))
 cfg.coords=true;assert.equal((boardSvg().match(/<text /g)||[]).length,16)
 cfg.coords=old;document.querySelector=query
}`)
run(`{
 for(const id of ['side','skill','games','pos','skillKind','skillStyle'])$(id).parentElement={}
 setup();startTrial('w',{type:'none'},1);move('e4')
 const saved=get('trial')
 $('kind').value='2';$('pos').value='0'
 menuTree().find(m=>m[0]==='Jogar')[1][0].run()
 if($('dialogTitle').textContent==='Nova partida')$('begin').onclick()
 assert(trial);assert.deepEqual(get('trial'),saved)
 assert.equal($('dialogTitle').textContent,'Comparar tentativas')
 closeModal();menuTree().find(m=>m[0]==='Arquivo')[1].find(m=>m?.t==='Estudos salvos').run()
 assert.equal(view,'');assert(trial)
 $('keep0').checked=true;$('endTrial').onclick()
 assert.equal(path[1].m,'e2e4');demo()
}`)
run(`{
 const saved=get('lib',[]),a={...parseStudy('1.e4'),currentId:'1'},b={...parseStudy('1.d4 {Meu plano}'),currentId:'1'}
 put('lib',[a])
 const copy=JSON.stringify({app:'gambito',lib:[],recent:[b]})
 assert.equal(restoreBackup(copy),1);assert.equal(restoreBackup(copy),0)
 const lib=get('lib');assert.equal(lib[1].root.kids[0].note,'Meu plano');assert.notEqual(lib[0].currentId,lib[1].currentId)
 put('lib',saved)
}`)
run(`{
 // Abertura pela posição: ordens diferentes, mesmo nome. FEN conhecida também vale.
 setup(start,'d4 Nf6 c4 e6 Nc3 Bb4'.split(' '));const a=opening()[2]
 setup(start,'c4 e6 Nc3 Nf6 d4 Bb4'.split(' '));assert.equal(opening()[2],a);assert(a.startsWith('Defesa Nimzoíndia'))
 setup(start,'e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6'.split(' '));assert.equal(opening().slice(1).join(' '),'B90 Defesa Siciliana · Variante Najdorf')
 go(0);assert.equal(opening()[2],'Posição inicial');go(1);assert.equal(opening()[1],'B00')
 // Chance de vitória, classificação e precisão.
 assert.equal(winChance(0),50);assert(winChance(300)>74&&winChance(300)<76);assert.equal(winChance(29998),winChance(1000))
 assert.equal(verdict({ev:900},{ev:700},true),0);assert.equal(verdict({ev:0},{ev:-120},true),2);assert.equal(verdict({ev:0},{ev:250},false),3);assert.equal(verdict({ev:0},{},true),0)
 assert.equal(moveAccuracy(0),100);assert(moveAccuracy(100)<1)
 setup(start,'e4 e5 Bc4 Nc6 Qh5 Nf6 Qxf7#'.split(' '));assert.equal(report(),null)
 ;[20,30,25,20,25,10,29998,30000].forEach((v,i)=>path[i].ev=v)
 path[5].best=['g7g6'];go(7)
 const r=report();assert.equal(r.b.count[3],1);assert.equal(r.w.count[3],0);assert(r.w.accuracy>r.b.accuracy)
 assert.deepEqual([...faults('b')],[6]);assert.equal(faults('w').length,0);assert.equal(bestSan(6),'g6')
 assert.equal(verdict({ev:500,best:['a2a3']},{ev:-500,m:'a2a3'},true),0)
 // Treino do erro: lance da partida é recusado, o melhor é aceito, e o estudo não muda.
 const before=pgn(),size=JSON.stringify(path[0]).length
 startDrill('b');assert.equal(at,5);assert(flip);assert(!power)
 move({from:'g8',to:'f6'});assert.equal(drill.state,'find');assert.equal(at,5)
 move({from:'g7',to:'g6'});assert.equal(drill.state,'done');assert.equal(drill.right,1)
 endDrill();assert.equal(drill,null);assert(power);assert(!flip);assert.equal(at,7);assert.equal(pgn(),before);assert.equal(JSON.stringify(path[0]).length,size)
 startDrill('b');nav(2);assert.equal(drill,null);assert(power)
 // Relógio e avaliação do PGN saem do comentário e voltam na exportação.
 const src='1. e4 { [%eval 0.3] [%clk 0:05:00] } 1... e5 { [%eval #-3] [%clk 0:04:58] Texto }'
 readGame('[Event "X"]\\n\\n'+src+' *')
 assert.equal(path[1].note,undefined);assert.equal(path[1].clk,'0:05:00');assert.equal(path[1].ev,30);assert.equal(path[2].note,'Texto');assert(path[2].ev<-29000)
 const again=pgn();assert(again.includes('[%eval 0.3]'));assert(again.includes('[%clk 0:04:58]'));readGame(again);assert.equal(pgn(),again)
 readGame('1. e4 {[%eval abc]} *');assert.equal(path[1].note,'[%eval abc]')
 // Vários jogos.
 const many='[Event "A"]\\n[White "Ana"]\\n\\n1. e4 *\\n\\n[Event "B"]\\n[White "Bia"]\\n\\n1. d4 d5 *'
 assert.equal(splitGames(many).length,2);assert.equal(gameTags(splitGames(many)[1]).White,'Bia')
 // Recentes: o que não foi salvo não se perde ao abrir outro estudo.
 put('recent',[]);setup(start,['e4','c5']);path[1].note='meu';setup(start,['d4']);assert.equal(get('recent').length,2);assert.equal(get('recent')[0].root.kids[0].note,'meu')
 // Cópia de segurança.
 put('lib',[{...snapshot(),gameName:'Um',currentId:'1',date:'x'}])
 const copy=JSON.stringify({app:'gambito',version:1,lib:get('lib'),solved:['Corredor']})
 assert.equal(restoreBackup(copy),0);put('lib',[]);assert.equal(restoreBackup(copy),1);assert.equal(get('lib')[0].gameName,'Um')
 const bad=JSON.parse(copy);bad.lib[0].root.kids[0].m='e2e5'
 assert.throws(()=>restoreBackup(JSON.stringify(bad)));assert.throws(()=>restoreBackup('{"app":"outro"}'));assert.equal(get('lib').length,1)
 console.log('ok relatório, erros, aberturas, relógio do PGN e cópia de segurança')
}`)
run(`{
 // Treino dos erros: o que vence hoje vem antes, com no máximo dez novos por dia.
 const now=new Date(2026,11,23,9),day=n=>new Date(2026,11,23+n,20).toISOString()
 const card=(due,reps=3,last=-5)=>({due:day(due),reps,last_review:day(last)})
 const list=[...Array(14)].map((_,i)=>({id:i,cartao:null})).concat({id:50,cartao:card(0)},{id:51,cartao:card(-2)},{id:52,cartao:card(1)},{id:53,cartao:{fora:true}})
 assert.equal(dueToday(list,now).map(e=>e.id).join(),'51,50,0,1,2,3,4,5,6,7,8,9')
 list[0].cartao=list[1].cartao=card(3,1,0)
 assert.equal(dueToday(list,now).length,10)
 let c=graded(null,true,now);const good=c.scheduled_days
 assert(good>=2&&graded(null,false,now).scheduled_days<good)
 for(let i=0;i<8;i++)c=graded(c,true,new Date(c.due))
 assert(c.scheduled_days>30&&c.scheduled_days<=365)
 assert.equal([0,.5,1,1.5,10].map(points).join(),'0,½,1,1½,10')
 // Toda abertura da disputa é legal e chega ao mesmo ponto, com as brancas jogando.
 for(const o of duelOpenings){const b=new Chess();for(const m of o.split(' '))assert(b.move(m),o+' '+m);assert.equal(b.turn(),'w',o)}
 // Só vale encerrar antes quando os lances seguidos concordam.
 setup(start,'e4 e5 Nf3 Nc6 Bc4 Bc5'.split(' '));series={}
 path.forEach(n=>n.ev=1200);assert.equal(settle(),'1-0')
 path[3].ev=300;assert.equal(settle(),'')
 path.forEach(n=>n.ev=-1200);assert.equal(settle(),'0-1')
 path.forEach(n=>n.ev=0);assert.equal(settle(),'')
 series=null;path.forEach(n=>n.ev=1200);assert.equal(settle(),'')
 console.log('ok motores, disputa e treino em dias espaçados')
}`)
run(`
// Notas dos lances: o sacrifício de verdade é brilhante; a troca, a retomada e a peça já perdida não são.
{
 const rate=(text,i,before,after)=>{readGame(text);path.forEach(n=>n.ev=20);path[i-1].ev=before;path[i].ev=after;path[i-1].best=[path[i].m];return isBrilliant(i)}
 const legal='1. e4 e5 2. Nf3 d6 3. Bc4 Bg4 4. Nc3 g6 5. Nxe5 Bxd1 6. Bxf7+ Ke7 7. Nd5# 1-0'
 assert.equal(rate(legal,9,150,300),true)
 assert.equal(rate(legal,9,150,-50),false)
 assert.equal(rate(legal,9,900,990),false)
 assert.equal(rate('1. e4 d5 2. exd5 Qxd5 3. Nc3 Qa5 *',4,20,20),false)
 assert.equal(rate('1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Bxc6 dxc6 *',7,20,20),false)
 // O bispo entregue em h7 vale; o cavalo atacado que só foge, não.
 assert.equal(rate('[SetUp "1"]\\n[FEN "r1bq1rk1/pppn1ppp/4pn2/3p4/1b1P4/2NBPN2/PPP2PPP/R1BQK2R w KQ - 0 7"]\\n\\n7. Bxh7+ Kxh7 8. Ng5+ Kg8 *',1,60,150),true)
 readGame('1. e4 e5 2. Nf3 Nc6 3. Bb5 h6 4. O-O *');path.forEach(n=>{n.ev=20;n.best=['a1a1']})
 assert.equal(bookPly(),5);assert.equal(grade(1),'book');assert.equal(grade(6),'fine')
 path[6].ev=60;assert.equal(grade(6),'good');path[6].ev=160;assert.equal(grade(6),'warn')
 path[7].best=undefined;path[6].best=['e1g1'];path[7].ev=160;assert.equal(grade(7),'best')
 // Editar guarda e devolve tudo, também na partida que começa com as pretas.
 readGame('[SetUp "1"]\\n[FEN "4k3/8/8/8/8/8/8/4K2R b K - 0 27"]\\n\\n27... Kd7 (27... Kf8) 28. O-O *')
 const kept=pgn();assert.equal(movesUpTo(path[2]),'27... Kd7 28. O-O')
 promote(path[0].kids[1]);assert.equal(path[0].kids[0].san,'Kf8');undo();assert.equal(pgn(),kept);redo();assert.equal(path[0].kids[0].san,'Kf8');undo()
 cutFrom(path[1]);assert.equal(path[0].kids.length,1);undo();assert.equal(pgn(),kept)
 // Tempo esgotado: no crazyhouse a dama no bolso basta para vencer. No xadrez comum, rei sozinho dá empate.
 for(const [fen,result] of [['4k3/8/8/8/8/8/8/4K3[Q] b - - 0 1','1-0'],['4k3/8/8/8/8/8/8/4K3[q] w - - 0 1','0-1'],['4k3/8/8/8/8/8/8/4K3[] b - - 0 1','1-0'],['4k3/7q/8/8/8/8/8/4K3 b - - 0 1','1/2-1/2'],['4k3/7q/8/8/8/8/8/4K2R b - - 0 1','1-0']]){
  setup(fen,[]);attachClocks({type:'clock',w:60000,b:60000,winc:0,binc:0},'human');startTick();expireClock()
  assert.equal(path.at(-1).timeResult,result,fen);clearClocks();ended=''
 }
 // Revisão com perguntas: nem a sequência, nem as variantes, nem o comentário do lance atual aparecem antes da resposta.
 readGame('1. e4 e5 (1... c5 2. Nf3 d6 {o plano é d4} (2... Nc6 3. Bb5) 3. d4) 2. Nf3 Nc6 *')
 path=[path[0],path[0].kids[0],path[0].kids[0].kids[1]];while(path.at(-1).kids.length)path.push(path.at(-1).kids[0]);go(4)
 const seen=()=>notation().replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ').trim()
 assert(seen().includes('d4')&&seen().includes('Bb5'))
 drill={guided:true,state:'find',list:[5],k:0,side:'w'}
 assert.equal(seen(),'1 e4 c5 2 Cf3 d6')
 drill=null;go(2);drill={guided:true,state:'find',list:[3],k:0,side:'w'};assert.equal(seen(),'1 e4 c5');drill.state='done';assert(seen().includes('Bb5'));drill=null
 // Duas janelas: o que se parte em comum decide quem apagou, quem mudou e quem criou.
 const st=(id,name,moves)=>{setup(start,moves,{});return {...snapshot(),currentId:String(id),gameName:name}}
 const A=st(1,'A',['e4']),B=st(2,'B',['d4']),A2=st(1,'A',['e4','e5']),A3=st(1,'A',['e4','c5']),names=l=>l.map(s=>s.gameName+':'+(s.root.kids[0]?.kids[0]?.san||'')).join()
 assert.equal(names(mergeKept('lib',[A,B],[],[A])),'B:','apagado aqui, não volta')
 assert.equal(names(mergeKept('lib',[],[A,B],[A])),'B:','apagado lá, não volta')
 assert.equal(names(mergeKept('lib',[A2],[],[A])),'A:e5','apagado aqui e mudado lá, fica')
 assert.equal(names(mergeKept('lib',[A2,B],[A],[A])),'A:e5,B:','a mudança da outra janela vale')
 const both=mergeKept('lib',[A2],[A3],[A]);assert.equal(names(both),'A:c5,A (outra janela):e5');assert(both[1].currentId&&both[1].currentId!=='1')
 assert.equal(names(mergeKept('lib',[A],[B],null)),'B:,A:','sem ponto comum, nada se perde')
 assert.deepEqual({...mergeKept('cfg',{a:1,b:2,c:3},{a:5,b:0},{a:1,b:0})},{a:5,b:2,c:3})
 // A cópia dos estudos é conferida inteira antes de gravar, e restaurar duas vezes não duplica.
 const file=x=>JSON.stringify({app:'gambito',version:1,lib:[A,A,{...A,gameName:'Outro nome'}],recent:[],solved:['3'],...x})
 put('lib',[]);put('solved',[])
 for(const bad of [{solved:12},{version:999},{recent:5},{lib:[A,{base:start}]}]){assert.throws(()=>restoreBackup(file(bad)));assert.equal(get('lib',[]).length,0)}
 assert.throws(()=>restoreBackup('{"app":"gambito"'),/com defeito/)
 assert.equal(restoreBackup(file({})),2);assert.equal(restoreBackup(file({})),0);assert.equal(get('lib',[]).length,2);assert.equal(get('solved',[]).join(),'3')
 put('lib',[]);put('solved',[]);setup(start,[],{})
 console.log('ok notas dos lances e edição da árvore')
 console.log('ok relógio no crazyhouse, pergunta sem pista, duas janelas e cópia dos estudos')
}
`)
run(`(async()=>{
 const send=ask,answers=[]
 ask=()=>new Promise(resolve=>answers.push(resolve))
 const old=openGame({id:1}),latest=openGame({id:2})
 answers[1]({pgn:'1.d4'});await latest
 answers[0]({pgn:'1.e4'});await assert.rejects(old,/cancelada/)
 assert.equal(path[1].m,'d2d4')
 const slow=openGame({id:3});setup(start,['c4'])
 answers[2]({pgn:'1.e4'});await assert.rejects(slow,/cancelada/)
 assert.equal(path[1].m,'c2c4');ask=send
})()`).catch(e=>{console.error(e);process.exitCode=1})
