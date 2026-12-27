// Regras do crazyhouse. Contagens publicadas no teste do Fairy-Stockfish e, com FAIRY=/caminho/do/motor,
// partidas ao acaso em que cada lista de lances e cada posição são comparadas com as do motor.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{spawn}=require('node:child_process')
const code=fs.readFileSync(__dirname+'/../src/casa.js','utf8'),{Casa,casaFen,casaStart}=vm.runInThisContext('(()=>{'+code+';return {Casa,casaFen,casaStart}})()')
for(const [f,d,n] of [[casaStart,4,197281],['2k5/8/8/8/8/8/8/4K3[QRBNPqrbnp] w - - 0 1',2,75353],['2k5/8/8/8/8/8/8/4K3[Qn] w - - 0 1',3,88634],['2k5/8/8/8/8/8/8/4K3/Qn w - - 0 1',3,88634],['r1bqk2r/pppp1ppp/2n1p3/4P3/1b1Pn3/2NB1N2/PPP2PPP/R1BQK2R[] b KQkq - 0 1',3,58057]])assert.equal(new Casa(casaFen(f)).perft(d),n,f)
const play=(list,fen)=>{const b=new Casa(fen);for(const m of list.split(' '))assert(b.move(m),m+' em '+b.fen());return b}
// Peão promovido volta a ser peão no bolso de quem o captura.
let b=play('bxa8=Q Nc7 Qxd8+ Kxd8','r2qk3/1P6/n7/8/8/8/8/4K3[] w - - 0 1')
assert.equal(b.fen(),'3k4/2n5/8/8/8/8/8/4K3[QRp] w - - 0 3')
while(b.undo());assert.equal(b.fen(),'r2qk3/1P6/n7/8/8/8/8/4K3[] w - - 0 1')
// Mate que se defende com uma peça do bolso não é mate. Sem ela, é.
assert(play('Re8+','6k1/5ppp/8/8/8/8/8/4R1K1[n] w - - 0 1').in_checkmate()===false)
assert(play('Re8#','6k1/5ppp/8/8/8/8/8/4R1K1[] w - - 0 1').in_checkmate())
assert.equal(play('e4 d5 exd5 Qxd5 P@e4').pgn(),'1. e4 d5 2. exd5 Qxd5 3. P@e4')
assert(play('Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1 Ng8').in_threefold_repetition())
assert(!play('Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1').in_threefold_repetition())
// Peão do bolso não vai para a primeira nem para a última fileira.
assert(!new Casa('4k3/8/8/8/8/8/8/4K3[P] w - - 0 1').moves().some(m=>/@.[18]/.test(m)))
for(const bad of ['x','8/8/8/8/8/8/8/8 w - - 0 1','rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR[K] w KQkq - 0 1','rnbqkbnr/pppppppp/9/8/8/8/PPPPPPPP/RNBQKBNR[] w KQkq - 0 1'])assert.equal(new Casa().load(bad),false)
console.log('OK regras')
async function compare(){
 const p=spawn(process.env.FAIRY,{stdio:['pipe','pipe','ignore']});let text='',wake
 p.stdout.on('data',d=>{text+=d;wake?.()})
 const ask=async(s,end)=>{text='';p.stdin.write(s+'\n');while(!end.test(text))await new Promise(r=>wake=r);return text}
 await ask('uci\nsetoption name UCI_Variant value crazyhouse\nisready',/readyok/)
 let seed=+(process.env.SEMENTE||7),count=0,games=0,mates=0,stop=Date.now()+(+process.env.SEGUNDOS||25)*1000
 const rnd=n=>{seed=(seed*1103515245+12345)%2147483648;return Math.floor(seed/2147483648*n)}
 while(Date.now()<stop){
  const g=new Casa();games++
  for(let i=0;i<160;i++){
   const fen=g.fen(),out=await ask('position fen '+fen+'\ngo perft 1',/Nodes searched: \d+\s/)+await ask('d\nisready',/readyok/)
   const theirs=[...out.matchAll(/^(\S+): 1$/gm)].map(m=>m[1]).sort(),list=g.moves({verbose:true}),mine=list.map(m=>m.from+m.to+(m.promotion||'')).sort()
   assert.deepEqual(mine,theirs,fen)
   assert.equal(!/^Checkers:\s*$/m.test(out),g.in_check(),fen)
   const f=/^Fen: (.*)$/m.exec(out)[1].split(' '),h=fen.split(' ');assert.deepEqual([f[0],f[1],f[2]],[h[0],h[1],h[2]])
   count++
   if(!list.length){if(g.in_checkmate())mates++;break}
   assert.equal(new Set(list.map(m=>m.san)).size,list.length,'notação repetida em '+fen)
   // Metade das vezes captura ou solta uma peça, para o bolso andar cheio.
   const rich=list.filter(m=>m.captured||m.flags==='d'||m.promotion),from=rich.length&&rnd(2)?rich:list,m=from[rnd(from.length)]
   const made=g.move(rnd(2)?m.san:{from:m.from,to:m.to,promotion:m.promotion});assert(made,m.san+' '+fen);const next=g.fen();g.undo();assert.equal(g.fen(),fen);g.move(m.san);assert.equal(g.fen(),next)
  }
 }
 p.stdin.write('quit\n');console.log('OK motor',games,'partidas,',count,'posições iguais,',mates,'mates')
}
if(process.env.FAIRY)compare().catch(e=>{console.error(e.message);process.exit(1)})
