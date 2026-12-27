// Runs off the UI thread. All scores here use the side-to-move perspective.
const value={p:100,n:321,b:335,r:505,q:930,k:20000}
function square(i){return 'abcdefgh'[i&7]+(8-(i>>4))}
function uci(m){return square(m.from)+square(m.to)+(m.promotion||'')}
function evaluate(g){
 let score=0,phase=0, bishops=[0,0],files=new Int8Array(16), kings=[];
 for(let i=0;i<120;i++){
  if(i&8){i+=7;continue}
  let p=g.raw.board[i]; if(!p)continue
  let white=p.color==='w',s=white?1:-1,x=i&7,y=white?7-(i>>4):i>>4;
  let c=7-Math.abs(x-3.5)-Math.abs(y-3.5),v=value[p.type];
  switch(p.type){
   case 'p':v+=y*y*2+c*3+(x>=3&&x<=4&&y>=3?13:0);if(files[x+(white?0:8)]++)v-=16;break
   case 'n':v+=c*10-(y===0?15:0);phase++;break
   case 'b':v+=c*5-(y===0?10:0);phase++;bishops[+white]++;break
   case 'r':v+=y===6?25:c;phase+=2;break
   case 'q':v+=c*2;phase+=4;break
   case 'k':kings.push({s,x,y,c});break
  }
  score+=s*v
 }
 for(const {s,x,y,c} of kings)score+=s*(phase<7?c*10:-y*14+(y===0&&(x===6||x===2)?36:0)-c*3)
 score+=30*((bishops[1]>=2)-(bishops[0]>=2))
 return (g.turn()==='w'?score:-score)+6
}
function moveRank(m){return (m.captured?10*value[m.captured]-value[m.piece]:0)+(value[m.promotion]||0)}
function analyse({fen,ms,limit=3,depth=6},emit){
 const g=new Chess(fen),r=g.raw,until=performance.now()+ms;
 let nodes=0,stop={},killers=[],completed=false
 function search(d,alpha,beta,ply,pv){
  if((++nodes&255)===0&&completed&&performance.now()>until)throw stop
  const check=g.in_check()
  if(r.draw())return check&&g.in_checkmate()?-30000+ply:0
  if(d<=0&&!check){
   const stand=evaluate(g)
   if(stand>=beta)return stand
   alpha=Math.max(alpha,stand)
  }
  const moves=r.moves()
  if(!moves.length)return check?-30000+ply:0
  if(d<=-4)return evaluate(g)
  let todo=d>0||check?moves:moves.filter(m=>m.captured||m.promotion)
  const priority=m=>moveRank(m)+(killers[ply]===m.from*128+m.to?60:0)
  todo.sort((a,b)=>priority(b)-priority(a))
  for(const m of todo){
   r.make(m)
   let child=[],v=-search(d-1,-beta,-alpha,ply+1,child)
   r.undo()
   if(v>=beta){if(!m.captured)killers[ply]=m.from*128+m.to;return v}
   if(v>alpha){alpha=v;pv.splice(0,pv.length,uci(m),...child)}
  }
  return alpha
 }
 let root=r.moves().sort((a,b)=>moveRank(b)-moveRank(a))
 for(let d=1;d<=depth;d++){
  let lines=[]
  try{
   for(const move of root){
    const line=[],bound=lines.length>=limit?lines[limit-1].score:-31000
    r.make(move)
    let score=-search(d-1,-31000,-bound,1,line)
    r.undo()
    if(score>bound){
     lines.push({move,score,pv:[uci(move),...line]})
     lines.sort((a,b)=>b.score-a.score)
     if(lines.length>limit)lines.pop()
    }
   }
  }catch(e){if(e===stop)break;throw e}
  root=[...lines.map(l=>l.move),...root.filter(m=>!lines.some(l=>l.move===m))]
  completed=true
  emit({depth:d,nodes,lines:lines.map(({score,pv})=>({score,pv}))})
  if(Math.abs(lines[0]?.score)>29000||performance.now()>until)break
 }
}
self.onmessage=e=>{let last;analyse(e.data,res=>{last=res;postMessage(res)});postMessage({...last,done:true})}
