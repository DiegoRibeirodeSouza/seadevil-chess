// Regras do crazyhouse: a peça capturada muda de cor, vai para o bolso e pode voltar ao tabuleiro.
// A própria FEN diz qual é a variante. Com bolso, mesmo vazio, "[]", vale o crazyhouse.
// O objeto responde às mesmas perguntas do de xadrez comum. Um lance solto sai de "N@" em vez de uma casa.
const isCasa=fen=>typeof fen==='string'&&fen.includes('[')
const casaStart='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR[] w KQkq - 0 1'
// O Lichess escreve o bolso como nona fileira.
function casaFen(fen,force=false){
 const [layout,...rest]=fen.trim().split(/\s+/),rows=layout.split('/')
 if(isCasa(layout)||!force&&rows.length!==9)return fen
 return [rows.slice(0,8).join('/')+'['+(rows[8]||'').replace('-','')+']',...rest].join(' ')
}
const Casa=(()=>{
 const L=[[1,2],[2,1],[-1,2],[-2,1],[1,-2],[2,-1],[-1,-2],[-2,-1]],X=[[1,1],[1,-1],[-1,1],[-1,-1]],T=[[1,0],[-1,0],[0,1],[0,-1]],Q=[...X,...T]
 const kinds='pnbrq',cell=(x,y)=>x>=0&&x<8&&y>=0&&y<8?y*8+x:-1,name=s=>'abcdefgh'[s&7]+((s>>3)+1),place=s=>'abcdefgh'.indexOf(s[0])+(s[1]-1)*8,other=c=>c==='w'?'b':'w'
 const emptyHand=()=>({p:0,n:0,b:0,r:0,q:0})
 // Uma torre, ou o rei, que sai da casa de origem, ou é capturada nela, leva junto o direito ao roque.
 const guards={0:'Q',7:'K',4:'KQ',56:'q',63:'k',60:'kq'}
 return class{
  constructor(fen){if(!fen||!this.load(fen))this.load(casaStart)}
  load(fen){
   const m=/^([pnbrqkPNBRQK1-8/~]+)\[([pnbrqPNBRQ]{0,62})\] ([wb]) (-|K?Q?k?q?) (-|[a-h][36]) (\d+) ([1-9]\d*)$/.exec(fen)
   if(!m)return false
   const board=Array(64).fill(null),rows=m[1].split('/')
   if(rows.length!==8)return false
   for(let y=0;y<8;y++){
    let x=0
    for(const c of rows[y]){
     if(c==='~'){const p=x&&board[(7-y)*8+x-1];if(!p||'pk'.includes(p.type))return false;p.made=true}
     else if(c>'0'&&c<'9')x+=+c
     else if(x<8)board[(7-y)*8+x++]={type:c.toLowerCase(),color:c<'a'?'w':'b'}
     else return false
    }
    if(x!==8)return false
   }
   this.b=board;this.hand={w:emptyHand(),b:emptyHand()}
   for(const c of m[2])this.hand[c<'a'?'w':'b'][c.toLowerCase()]++
   this.side=m[3];this.castle=m[4]==='-'?'':m[4];this.ep=m[5]==='-'?-1:place(m[5]);this.half=+m[6];this.full=+m[7]
   this.first=fen;this.past=[];this.kings()
   this.fresh();return true
  }
  kings(){this.king={w:-1,b:-1};for(let s=0;s<64;s++)if(this.b[s]?.type==='k')this.king[this.b[s].color]=s}
  fresh(){this.list=null}
  attacked(s,by){
   if(s<0)return false
   const x=s&7,y=s>>3,b=this.b,d=by==='w'?-1:1
   for(const [i,j] of L){const p=b[cell(x+i,y+j)];if(p&&p.type==='n'&&p.color===by)return true}
   for(const i of [-1,1]){const p=b[cell(x+i,y+d)];if(p&&p.type==='p'&&p.color===by)return true}
   for(let k=0;k<8;k++){
    const [i,j]=Q[k]
    for(let u=x+i,v=y+j,n=1,q;(q=cell(u,v))>=0;u+=i,v+=j,n++){
     const p=b[q];if(!p)continue
     if(p.color===by&&(p.type==='q'||p.type===(k<4?'b':'r')||n===1&&p.type==='k'))return true
     break
    }
   }
   return false
  }
  // Lances internos: s sai, t chega, d peça do bolso, u promoção, e peão tomado de passagem, r torre do roque.
  pseudo(){
   const out=[],b=this.b,c=this.side,foe=other(c),up=c==='w'?1:-1
   for(let s=0;s<64;s++){
    const p=b[s];if(!p||p.color!==c)continue
    const x=s&7,y=s>>3
    if(p.type==='p'){
     const add=(t,more)=>{if(t>>3===0||t>>3===7)for(const u of 'qrbn')out.push({s,t,u});else out.push({s,t,...more})}
     const one=cell(x,y+up),two=cell(x,y+2*up)
     if(one>=0&&!b[one]){add(one);if(y===(c==='w'?1:6)&&!b[two])out.push({s,t:two,two:one})}
     for(const i of [-1,1]){
      const t=cell(x+i,y+up);if(t<0)continue
      if(b[t]?.color===foe)add(t)
      else if(t===this.ep&&!b[t])add(t,{e:cell(x+i,y)})
     }
    }else if(p.type==='n'||p.type==='k'){
     for(const [i,j] of p.type==='n'?L:Q){const t=cell(x+i,y+j);if(t>=0&&b[t]?.color!==c)out.push({s,t})}
     const row=c==='w'?0:56,own=t=>b[t]?.type==='r'&&b[t].color===c
     if(p.type==='k'&&s===row+4&&this.castle&&!this.attacked(s,foe)){
      if(this.castle.includes(c==='w'?'K':'k')&&own(row+7)&&!b[row+5]&&!b[row+6]&&!this.attacked(row+5,foe))out.push({s,t:row+6,r:[row+7,row+5]})
      if(this.castle.includes(c==='w'?'Q':'q')&&own(row)&&!b[row+3]&&!b[row+2]&&!b[row+1]&&!this.attacked(row+3,foe))out.push({s,t:row+2,r:[row,row+3]})
     }
    }else for(const [i,j] of p.type==='b'?X:p.type==='r'?T:Q)for(let u=x+i,v=y+j,t;(t=cell(u,v))>=0;u+=i,v+=j){
     if(b[t]?.color===c)break
     out.push({s,t});if(b[t])break
    }
   }
   for(const d of kinds)if(this.hand[c][d])for(let t=0;t<64;t++)if(!b[t]&&(d!=='p'||t>7&&t<56))out.push({d,t})
   return out
  }
  play(m){
   const b=this.b,c=this.side,was={m,castle:this.castle,ep:this.ep,half:this.half,full:this.full}
   this.ep=-1
   if(m.d){this.hand[c][m.d]--;b[m.t]={type:m.d,color:c};this.half++}
   else{
    const p=was.piece=b[m.s],where=m.e??m.t,taken=b[where]
    if(taken){was.taken=taken;was.where=where;b[where]=null;this.hand[c][taken.made?'p':taken.type]++}
    b[m.s]=null;b[m.t]=m.u?{type:m.u,color:c,made:true}:p
    if(m.r){b[m.r[1]]=b[m.r[0]];b[m.r[0]]=null}
    if(p.type==='k')this.king[c]=m.t
    if(m.two!=null)this.ep=m.two
    for(const s of [m.s,m.t])if(guards[s])for(const k of guards[s])this.castle=this.castle.replace(k,'')
    this.half=taken||p.type==='p'?0:this.half+1
   }
   if(c==='b')this.full++
   this.side=other(c);return was
  }
  back(was){
   const b=this.b,{m}=was,c=other(this.side)
   Object.assign(this,{side:c,castle:was.castle,ep:was.ep,half:was.half,full:was.full})
   b[m.t]=null
   if(m.d){this.hand[c][m.d]++;return}
   b[m.s]=was.piece
   if(was.piece.type==='k')this.king[c]=m.s
   if(was.taken){b[was.where]=was.taken;this.hand[c][was.taken.made?'p':was.taken.type]--}
   if(m.r){b[m.r[0]]=b[m.r[1]];b[m.r[1]]=null}
  }
  legal(){
   if(this.list)return this.list
   const c=this.side,out=[]
   for(const m of this.pseudo()){const was=this.play(m);if(!this.attacked(this.king[c],this.side))out.push(m);this.back(was)}
   return this.list=out
  }
  write(m,suffix=true){
   let s
   if(m.d)s=m.d.toUpperCase()+'@'+name(m.t)
   else if(m.r)s=m.t&4?'O-O':'O-O-O'
   else{
    const p=this.b[m.s],take=m.e!=null||this.b[m.t]
    if(p.type==='p')s=(take?name(m.s)[0]+'x':'')+name(m.t)+(m.u?'='+m.u.toUpperCase():'')
    else{
     const twins=this.legal().filter(o=>!o.d&&o.t===m.t&&o.s!==m.s&&this.b[o.s].type===p.type)
     const [f,r]=name(m.s)
     s=p.type.toUpperCase()+(!twins.length?'':twins.every(o=>(o.s&7)!==(m.s&7))?f:twins.every(o=>o.s>>3!==m.s>>3)?r:f+r)+(take?'x':'')+name(m.t)
    }
   }
   if(suffix){
    const kept=this.legal(),was=this.play(m);this.list=null
    if(this.in_check())s+=this.legal().length?'+':'#'
    this.back(was);this.list=kept
   }
   return s
  }
  pretty(m){
   const taken=!m.d&&this.b[m.e??m.t],o={color:this.side,from:m.d?m.d.toUpperCase()+'@':name(m.s),to:name(m.t),flags:m.d?'d':m.r?m.t&4?'k':'q':m.e!=null?'e':taken?m.u?'cp':'c':m.u?'np':m.two!=null?'b':'n',piece:m.d||this.b[m.s].type,san:this.write(m)}
   if(taken)o.captured=taken.type
   if(m.u)o.promotion=m.u
   return o
  }
  moves({square,verbose}={}){
   const from=!square?null:square[1]==='@'?square[0].toLowerCase():place(square)
   const list=from==null?this.legal():this.legal().filter(m=>m.d?m.d===from:m.s===from)
   return list.map(m=>verbose?this.pretty(m):this.write(m))
  }
  read(text){
   const s=text.replace(/[+#!?]+$/,'').replace(/^0-0-0/,'O-O-O').replace(/^0-0/,'O-O')
   if(s==='O-O'||s==='O-O-O')return this.legal().find(m=>m.r&&(s==='O-O')===!!(m.t&4))
   const drop=/^([PNBRQ]?)@([a-h][1-8])$/.exec(s)
   if(drop)return this.legal().find(m=>m.d===(drop[1]||'p').toLowerCase()&&name(m.t)===drop[2])
   const m=/^([KQRBN]?)([a-h]?)([1-8]?)x?([a-h][1-8])(?:=?([QRBN]))?$/.exec(s);if(!m)return
   const [,type,f,r,to,u]=m,fit=this.legal().filter(o=>!o.d&&!o.r&&name(o.t)===to&&this.b[o.s].type===(type||'p').toLowerCase()&&(!f||name(o.s)[0]===f)&&(!r||name(o.s)[1]===r)&&(o.u||'')===(u||'').toLowerCase())
   return fit.length===1?fit[0]:undefined
  }
  move(v){
   const m=typeof v==='string'?this.read(v):v&&this.legal().find(m=>name(m.t)===v.to&&(m.d?m.d.toUpperCase()+'@':name(m.s))===v.from&&(!m.u||m.u===v.promotion))
   if(!m)return null
   const made=this.pretty(m)
   this.past.push(Object.assign(this.play(m),{san:made.san}));this.fresh()
   return made
  }
  undo(){
   const was=this.past.pop();if(!was)return null
   this.back(was);this.fresh();return {san:was.san}
  }
  get(s){const p=this.b[place(s)];return p?{type:p.type,color:p.color}:null}
  board(){return [7,6,5,4,3,2,1,0].map(y=>[0,1,2,3,4,5,6,7].map(x=>this.get(name(y*8+x))))}
  pocket(c){return {...this.hand[c]}}
  turn(){return this.side}
  layout(){
   let s=''
   for(let y=7;y>=0;y--){
    let gap=0
    for(let x=0;x<8;x++){
     const p=this.b[y*8+x];if(!p){gap++;continue}
     s+=(gap||'')+(p.color==='w'?p.type.toUpperCase():p.type)+(p.made?'~':'');gap=0
    }
    s+=(gap||'')+(y?'/':'')
   }
   const hold=c=>[...'qrbnp'].map(t=>t.repeat(this.hand[c][t])).join('')
   return s+'['+hold('w').toUpperCase()+hold('b')+']'
  }
  fen(){return [this.layout(),this.side,this.castle||'-',this.ep<0?'-':name(this.ep),this.half,this.full].join(' ')}
  in_check(){return this.attacked(this.king[this.side],other(this.side))}
  in_checkmate(){return this.in_check()&&!this.legal().length}
  in_stalemate(){return !this.in_check()&&!this.legal().length}
  // No Lichess não há regra dos 50 lances nem material insuficiente: o que sai do tabuleiro volta.
  insufficient_material(){return false}
  key(){return [this.layout(),this.side,this.castle,this.ep>=0&&this.legal().some(m=>m.e!=null)?this.ep:''].join(' ')}
  in_threefold_repetition(){
   const n=this.past.length;if(n<8)return false
   const now=this.key(),undone=[],kept=this.list
   let count=1
   while(this.past.length&&count<3){
    // Depois de perder o roque a posição de antes não volta mais.
    if(this.past.at(-1).castle!==this.castle)break
    const was=this.past.pop();this.back(was);this.fresh();undone.push(was)
    if(!(undone.length%2)&&this.key()===now)count++
   }
   while(undone.length){const was=undone.pop();this.play(was.m);this.past.push(was)}
   this.list=kept
   return count>=3
  }
  in_draw(){return this.in_stalemate()||this.in_threefold_repetition()}
  game_over(){return !this.legal().length||this.in_threefold_repetition()}
  perft(d){
   const list=this.legal();if(d<2)return d?list.length:1
   let n=0
   for(const m of list){const was=this.play(m);this.fresh();n+=this.perft(d-1);this.back(was)}
   this.list=list;return n
  }
  pgn(){
   let [,side,,,,n]=this.first.split(' '),out=[]
   this.past.forEach((p,i)=>{if(side==='w')out.push(n+'. '+p.san);else{out.push((i?'':n+'... ')+p.san);n++}side=other(side)})
   return out.join(' ')
  }
  get raw(){return {moves:()=>this.legal(),illegal:()=>this.attacked(this.king[other(this.side)],this.side),fifty:()=>false,draw:()=>false}}
 }
})()
const Chess=function(fen){return isCasa(fen)?new Casa(fen):new ChessComum(fen)}
