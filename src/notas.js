// Nota de cada lance, com cor e símbolo. Os limites, em pontos de chance de vitória, são os que os sites de xadrez publicam:
// até 2 excelente, até 5 bom. Daí em diante valem os três graus de verdict().
const grades={book:'Livro',bril:'Brilhante',best:'Melhor lance',fine:'Excelente',good:'Bom',mild:'Imprecisão',warn:'Erro',bad:'Erro grave'}
const gradeMark={bril:'!!',mild:'?!',warn:'?',bad:'??'}
const gradeShape={
 book:'<path d="M12 7.6C10.6 6.6 8.7 6.2 6 6.3v10c2.7-.1 4.6.3 6 1.3 1.4-1 3.3-1.4 6-1.3v-10c-2.7-.1-4.6.3-6 1.3zm0 0v9.8" fill="none" stroke="#fff" stroke-width="1.7" stroke-linejoin="round"/>',
 best:'<path d="m12 5.2 2.05 4.3 4.75.6-3.5 3.25.9 4.7L12 15.75l-4.2 2.3.9-4.7-3.5-3.25 4.75-.6z" fill="#fff"/>',
 fine:'<path d="m6.8 12.3 3.5 3.5 7-7.4" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
 good:'<circle cx="12" cy="12" r="3.2" fill="#fff"/>'
}
const gradeIcon=k=>'<svg class="grade '+k+'" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11.5"/>'+(gradeShape[k]||'<text x="12" y="17.3" text-anchor="middle">'+gradeMark[k]+'</text>')+'</svg>'
// Último lance da partida que ainda está nas aberturas conhecidas. Os lances antes dele são o caminho até lá.
function bookPly(){
 if(isCasa(base))return 0
 const end=Math.min(path.length-1,OPENING_PLIES)
 let b=null,last=0
 for(let i=1;i<=end;i++){
  const n=path[i]
  if(!openingSeen.has(n)){
   if(!openingAt.size)opening()
   if(!b){b=new Chess(base);for(let k=1;k<i;k++)b.move(obj(path[k].m))}
   b.move(obj(n.m));openingSeen.set(n,openingAt.get(positionKey(b)))
  }else b?.move(obj(n.m))
  if(openingSeen.get(n)!=null)last=i
 }
 return last
}
function grade(i,book=bookPly()){
 const n=path[i],before=path[i-1]
 if(!i||n.ev==null||before.ev==null||mixed(before,n))return ''
 const white=whiteMoved(i),fault=verdict(before,n,white)
 if(fault)return ['','mild','warn','bad'][fault]
 if(i<=book)return 'book'
 if(n.bril)return 'bril'
 if(before.best?.[0]===n.m)return 'best'
 return loss(before,n,white)<2?'fine':'good'
}
// Quanto o lado da vez ganha trocando peças numa casa, sempre com a menor peça primeiro.
const worth={p:1,n:3,b:3,r:5,q:9,k:99}
function exchange(b,s){
 const takes=b.moves({verbose:true}).filter(m=>m.to===s&&m.captured)
 if(!takes.length)return 0
 const m=takes.reduce((a,x)=>worth[x.piece]<worth[a.piece]?x:a)
 b.move(obj(coord(m)))
 const gain=worth[m.captured]-exchange(b,s)
 b.undo()
 return Math.max(0,gain)
}
// Brilhante: entrega material de verdade, é o melhor lance ou quase, e a partida ainda não estava decidida.
function isBrilliant(i){
 const n=path[i],before=path[i-1],white=whiteMoved(i),mine=v=>white?winChance(v):100-winChance(v)
 if(n.ev==null||before.ev==null||mine(before.ev)>93||mine(n.ev)<50||loss(before,n,white)>=2)return false
 const b=boardAt(i-1)
 if(b.moves().length<3)return false
 const other=b.fen().split(' ');other[1]=opp(other[1]);other[3]='-'
 const made=b.move(obj(n.m)),paid=made.captured?worth[made.captured]:0,seen=new Set()
 if(made.promotion)return false
 for(const t of b.moves({verbose:true}).filter(m=>m.captured&&m.captured!=='p')){
  if(seen.has(t.to))continue
  seen.add(t.to)
  if(exchange(b,t.to)-paid<2)continue
  if(t.to===made.to)return true
  // Uma peça que já estava perdida antes do lance não é sacrifício.
  const was=new Chess()
  if(b.in_check()||was.load(other.join(' '))&&exchange(was,t.to)<2)return true
 }
 return false
}
// Só depois da análise completa, quando as avaliações já são firmes.
function findBrilliant(){
 const book=bookPly()
 for(let i=1;i<path.length;i++){
  delete path[i].bril
  if(!isCasa(base)&&i>book&&isBrilliant(i))path[i].bril=true
 }
}
function tallies(){
 const out={w:{},b:{}},book=bookPly()
 for(let i=1;i<path.length;i++){const k=grade(i,book);if(k){const side=out[whiteMoved(i)?'w':'b'];side[k]=(side[k]||0)+1}}
 return out
}
// Selo no canto da casa de chegada. A posição vai em porcentagem: nada aqui mede a tela.
let sealed=''
function sealUI(){
 const box=$('seal'),k=sealed&&!tried&&cfg.seal!==false&&at?sealed:''
 box.hidden=!k
 if(!k)return
 const [x,y]=xy(path[at].m.slice(2,4))
 box.className=k;box.title=grades[k];box.innerHTML=gradeIcon(k)
 // Na coluna da borda, o selo entra na casa em vez de sair do tabuleiro.
 if(in3d()){const p=project(x+1,y);box.style.left=pct(Math.min(.97,p.x));box.style.top=pct(p.y);return}
 box.style.left=Math.min(97,(x+1)*12.5-1.4)+'%';box.style.top=Math.max(3,y*12.5+1.4)+'%'
}
