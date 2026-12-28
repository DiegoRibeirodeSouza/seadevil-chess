// Editar a árvore de lances: promover, apagar e desfazer. Cada mudança sabe voltar atrás.
let undone=[],redone=[]
const editable=()=>!(drill||puzzle||mode==='play'||duel||matchClock||trial||ending||quiz||deck||live||locked||reviewing)
const canUndo=()=>editable()&&undone.at(-1)?.root===path[0],canRedo=()=>editable()&&redone.at(-1)?.root===path[0]
function parentOf(n){
 const stack=[path[0]]
 while(stack.length){const p=stack.pop();if(p.kids.includes(n))return p;stack.push(...p.kids)}
}
// Guarda como refazer e como desfazer. Abrir outra partida esvazia a lista, porque a árvore é outra.
function track(name,again,back){
 undone=undone.filter(x=>x.root===path[0]).slice(-49);redone=[]
 undone.push({name,again,back,root:path[0]})
}
function edit(name,again,back,said=''){
 track(name,again,back);again()
 if(said)say(said,'Desfazer',undo)
}
function undo(){
 if(!canUndo())return say(editable()?'Nada a desfazer.':'Só dá para desfazer na análise livre.')
 const x=undone.pop();redone.push(x);x.back();say('Desfeito: '+x.name+'.')
}
function redo(){
 if(!canRedo())return say(editable()?'Nada a refazer.':'Só dá para refazer na análise livre.')
 const x=redone.pop();undone.push(x);x.again();say('Refeito: '+x.name+'.')
}
// Mostra um lance qualquer da árvore. A continuação passa a ser a dele.
function show(n){
 const route=[]
 for(let p=n;p&&p!==path[0];p=parentOf(p))route.unshift(p)
 haltDuel();stopAuto();cancelReview();path=[path[0],...route]
 const there=path.length-1
 while(path.at(-1).kids.length)path.push(path.at(-1).kids[0])
 go(there)
}
const branchSize=n=>{let k=0;const stack=[n];while(stack.length){const x=stack.pop();k++;stack.push(...x.kids)}return k}
function cutFrom(n){
 const up=parentOf(n);if(!up||!editable())return
 const spot=up.kids.indexOf(n),here=path[at],k=branchSize(n),name='apagar '+local(n.san)
 edit(name,()=>{up.kids.splice(up.kids.indexOf(n),1);show(path.slice(0,at+1).includes(n)?up:path[at])},()=>{up.kids.splice(spot,0,n);show(here)},k>1?k+' lances apagados.':local(n.san)+' apagado.')
}
// Sobe um degrau: a variante troca de lugar com a que está acima dela.
function promote(n,whole=false){
 const steps=[]
 for(let p=n,up;(up=parentOf(p));p=up){
  const i=up.kids.indexOf(p)
  if(i>0){steps.push([up,p,i]);if(!whole)break}
 }
 if(!steps.length||!editable())return
 const old=steps.map(([up])=>[up,up.kids.slice()])
 edit(whole?'tornar linha principal':'promover variante',()=>{for(const [up,p,i] of steps){up.kids.splice(up.kids.indexOf(p),1);up.kids.splice(whole?0:i-1,0,p)}show(n)},()=>{for(const [up,kids] of old)up.kids.splice(0,up.kids.length,...kids);show(n)},whole?'Agora é a linha principal.':'Variante promovida.')
}
function trimBranches(){
 const old=[],here=path[at]
 for(let p=path[0];p;p=p.kids[0])if(p.kids.length>1)old.push([p,p.kids.slice()])
 if(!old.length||!editable())return
 edit('apagar variantes',()=>{for(const [p] of old)p.kids.length=1;let k=path[0],main=[k];while((k=k.kids[0]))main.push(k);show(main.includes(here)?here:main[Math.min(at,main.length-1)])},()=>{for(const [p,kids] of old)p.kids.splice(0,p.kids.length,...kids);show(here)},'Ficou só a linha principal.')
}
const hasNotes=()=>{const stack=[path[0]];while(stack.length){const n=stack.pop();if(n.note||n.nags?.length||n.before?.length||Object.keys(n.drawings||{}).length)return true;stack.push(...n.kids)}return false}
function trimNotes(){
 const old=[],stack=[path[0]]
 while(stack.length){const n=stack.pop();if(n.note||n.nags?.length||n.before?.length||n.drawings)old.push([n,{note:n.note,nags:n.nags,before:n.before,drawings:n.drawings}]);stack.push(...n.kids)}
 if(!old.length||!editable())return
 const redrawAll=()=>{remember();render()}
 edit('apagar anotações',()=>{for(const [n] of old)for(const k of ['note','nags','before','drawings'])delete n[k];redrawAll()},()=>{for(const [n,was] of old)for(const k in was)if(was[k]!==undefined)n[k]=was[k];redrawAll()},'Comentários, símbolos e desenhos apagados.')
}
// Lances do começo até aqui, em notação que os outros programas também leem.
function movesUpTo(n){
 const list=[];for(let p=n;p&&p!==path[0];p=parentOf(p))list.unshift(p)
 let [,turn,,,,num]=base.split(' ');num=+num
 return list.map((x,i)=>{const white=(turn==='w')===(i%2===0),s=(white?num+'. ':i?'':num+'... ')+x.san;if(!white)num++;return s}).join(' ')
}
const nodeItems=n=>{
 const up=n&&n!==path[0]&&parentOf(n),off=!editable(),main=!up||(()=>{for(let p=n,q=up;q;p=q,q=parentOf(q))if(q.kids[0]!==p)return false;return true})()
 return [
  {t:'Anotar…',off:off||!n,run:()=>{if(path[at]!==n)show(n);$('noteBtn').click()}},
  {t:'Copiar os lances até aqui',off:!up,run:async()=>say(await copyText(movesUpTo(n))?'Lances copiados.':'O navegador não deixou copiar.')},null,
  {t:'Promover variante',off:off||main,run:()=>promote(n)},
  {t:'Tornar linha principal',off:off||main,run:()=>promote(n,true)},null,
  {t:'Apagar daqui em diante',k:'Del',off:off||!up,bad:true,run:()=>cutFrom(n)}]
}
const editItems=()=>[
 {t:canUndo()?'Desfazer: '+undone.at(-1).name:'Desfazer',k:'Ctrl Z',off:!canUndo(),run:undo},
 {t:canRedo()?'Refazer: '+redone.at(-1).name:'Refazer',k:'Ctrl Y',off:!canRedo(),run:redo},null,
 ...nodeItems(path[at]),
 {t:'Apagar todas as variantes',off:!editable()||!hasBranches(),bad:true,run:trimBranches},
 {t:'Apagar todas as setas desenhadas',off:!drawnNodes(true).length,run:()=>wipeDrawings(drawnNodes())},
 {t:'Apagar todas as anotações',off:!editable()||!hasNotes(),bad:true,run:trimNotes}]
const hasBranches=()=>{for(let p=path[0];p;p=p.kids[0])if(p.kids.length>1)return true;return false}
// Botão direito num lance da notação.
$('moves').oncontextmenu=e=>{
 const n=listed[+e.target.closest('button[data-n]')?.dataset.n]
 if(!n)return
 e.preventDefault();popMenu(nodeItems(n),e.clientX,e.clientY,plyName(n))
}
function plyName(n){let k=0;for(let p=n;p&&p!==path[0];p=parentOf(p))k++;return plyLabel(k)+' '+local(n.san)}
document.addEventListener('keydown',e=>{
 if($('modal').open||view||e.target?.closest?.('input,textarea,select'))return
 const k=e.key.toLowerCase(),ctrl=e.ctrlKey||e.metaKey
 if(ctrl&&!e.altKey&&(k==='z'||k==='y')){e.preventDefault();return k==='y'||e.shiftKey?redo():undo()}
 if(k==='delete'&&!ctrl&&at&&editable()){e.preventDefault();cutFrom(path[at])}
})
