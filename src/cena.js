// As peças de verdade no tabuleiro 3D, desenhadas pela placa de vídeo (WebGL 2).
// Nada roda em laço: só se desenha quando o tabuleiro muda, durante o deslize de um lance e enquanto a pessoa gira a vista.
// As casas e a moldura continuam no CSS. O #men diz quais peças existem e onde; esta parte só as pinta por cima, com a mesma perspectiva.
const VERT=`#version 300 es
layout(location=0) in vec3 p;layout(location=1) in vec2 m;layout(location=2) in vec4 n;layout(location=3) in vec2 t;
uniform mat3 R;uniform vec4 at,cam,quadro,luz;uniform vec2 az;uniform float esc;
out vec3 N,P,Q;out vec2 M,T;
void main(){
 vec3 q=p*esc/256.;float c=cos(at.w),s=sin(at.w);
 vec2 r=vec2(q.x*c-q.y*s,q.x*s+q.y*c);float z=q.z+at.z;
 if(luz.w>0.){r=r*luz.w+luz.xy*z;z=.2;}
 vec3 b=vec3(at.x+r.x/400.,at.y-r.y/400.,z/400.),v=R*b*cam.x;float w=1.-v.z/cam.z;
 gl_Position=vec4(quadro.x*cam.y*v.x+quadro.z*w,-quadro.y*cam.y*v.y-quadro.w*w,-v.z+luz.z,w);
 vec3 o=vec3(n.x*c-n.y*s,n.x*s+n.y*c,n.z);
 // Luzes do estúdio: acompanham de que lado a pessoa olha, mas não a altura do olhar.
 N=vec3(o.x*az.x+o.y*az.y,o.y*az.x-o.x*az.y,o.z);P=vec3(b.x*az.x-b.y*az.y,-b.x*az.y-b.y*az.x,b.z)*cam.x;Q=luz.w>0.?b:q;M=m;T=t;
}`
const FRAG=`#version 300 es
precision highp float;
in vec3 N,P,Q;in vec2 M,T;out vec4 cor;uniform sampler2D foto;
uniform vec4 luz;uniform vec3 olho,c0,c1,c2,metal;uniform float tipo,forca,semente;uniform vec4 tinta[9];
float hash(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ruido(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}
float nuvem(vec3 x){return .55*ruido(x)+.3*ruido(x*2.1+7.)+.15*ruido(x*4.3+3.);}
// Um refletor retangular do estúdio, visto no reflexo. Quanto mais áspera a peça, mais difusa a beirada.
float caixa(vec3 r,vec3 l,vec2 t,float a){
 vec3 L=normalize(l),X=normalize(cross(L,vec3(0,0,1))),Y=cross(X,L);float d=dot(r,L);if(d<=0.)return 0.;
 vec2 q=abs(vec2(dot(r,X),dot(r,Y))/d);vec2 e=1.-smoothstep(t-a,t+a,q);return e.x*e.y;
}
vec3 estudio(vec3 r,float a){
 vec3 c=mix(vec3(.10,.075,.055),vec3(.30,.32,.36),smoothstep(-.35,.7,r.z));
 float g=1./(1.+3.*a);
 c+=vec3(1.,.93,.83)*4.6*g*caixa(r,vec3(-150,-120,170),vec2(.26,.42),a);
 c+=vec3(1.,.92,.82)*3.4*g*caixa(r,vec3(150,50,120),vec2(.12,.5),a);
 return c+vec3(.8,.9,1.)*.75*g*caixa(r,vec3(90,-190,70),vec2(.5,.4),a);
}
void main(){
 if(luz.w>0.){if(max(abs(Q.x),abs(Q.y))>.5625)discard;cor=vec4(0,0,0,forca);return;}
 vec3 n=normalize(N),v=normalize(olho-P);
 float nv=dot(n,v);if(nv<0.){n=normalize(n-v*nv*1.02);nv=.02;}
 float ouro=smoothstep(.35,.65,M.x),ao=M.y,asp=.10,liso=.2;vec3 base=c1,liga=metal;
 bool pele=tipo>4.5,mar=tipo>3.5&&!pele,maq=tipo>2.5&&tipo<3.5,pau=tipo>.5&&tipo<2.5;
 // Peças de vários materiais: o canal do ouro traz o número de cada um. Os quatro primeiros são metais, com encardido nos cantos.
 if(maq){int i=int(M.x*255.+.5);base=tinta[i].rgb;asp=liso=tinta[i].w;ouro=i<4?1.:0.;liga=base*mix(vec3(.30,.24,.20),vec3(1.),smoothstep(.10,.55,ao));}
 if(pau){
  vec3 q=Q+vec3(28,21,8)*semente;
  float anel=length((q+vec3(19,-4,0))*vec3(1,1,.044))+4.1*nuvem(q*vec3(1,1,.27)*.087);
  float f=fract(anel*(tipo>1.5?.34:.48));anel=mix(.4,.78,smoothstep(0.,.15,f));anel=mix(anel,.14,smoothstep(.47,.925,f));anel=mix(anel,.4,smoothstep(.925,1.,f));
  float fibra=nuvem(q*vec3(1.42,1.42,.145)),poro=ruido(q*vec3(6.5,6.5,.66)),t=mix(.46,fibra*.58+anel*.36+poro*.29-.12,.62);
  base=t<.5?mix(c0,c1,smoothstep(.12,.5,t)):mix(c1,c2,smoothstep(.5,.88,t));
  asp=(tipo>1.5?.42:.2)+.12*poro;ouro=0.;
 }
 // Peças feitas de fotografia: a cor vem da textura, e o relevo fino, do canal da transparência dela.
 if(pele){
  vec4 f=texture(foto,T);base=pow(f.rgb,vec3(2.2))*c1;asp=.16;ouro=0.;
  vec3 px=dFdx(P),py=dFdy(P),a=cross(py,n),b=cross(n,px);float d=dot(px,a);
  vec2 h=vec2(texture(foto,T+dFdx(T)).a,texture(foto,T+dFdy(T)).a)-f.a;
  vec3 g=sign(d)*(h.x*a+h.y*b)*.0022;n=normalize(abs(d)*n-g+n*1e-9);nv=max(dot(n,v),.02);
 }
 // Mármore: veios finos que se partem, mais uma névoa larga e fraca.
 if(mar){
  vec3 q=(Q+vec3(31,17,23)*semente)*.062;q+=1.15*vec3(ruido(q*1.7),ruido(q*1.7+5.),ruido(q*1.7+9.));
  float pr=step(c1.r,.1),a=abs(nuvem(q)-.5),b2=abs(nuvem(q*2.3+4.)-.5),v1=(1.-smoothstep(0.,mix(.024,.011,pr),a))*smoothstep(.34,mix(.6,.75,pr),ruido(q*1.3+2.)),v2=(1.-smoothstep(0.,.013,b2))*mix(.45,.0,pr),nevoa=smoothstep(.16,0.,a)*mix(.24,.0,pr);
  base=mix(c1,c0,clamp(v1*.9+v2+nevoa,0.,1.));asp=.13;ouro=0.;
 }
 vec3 r=reflect(-v,n);float oc=mix(ao,1.,.15),f=pow(1.-nv,5.);
 float k1=max(dot(n,normalize(vec3(-150,-120,170))),0.),k2=max(dot(n,normalize(vec3(150,50,120))),0.),k3=max(dot(n,normalize(vec3(90,-190,70))),0.);
 vec3 luzes=vec3(1.,.94,.85)*.62*k1+vec3(1.,.93,.83)*.26*k2+vec3(.85,.92,1.)*.12*k3+mix(vec3(.07,.055,.045),vec3(.19,.20,.225),n.z*.5+.5)*ao+vec3(1.5,1.35,1.2)*smoothstep(.6,.98,-n.z)*ao*(pau?step(1.5,tipo):0.);
 vec3 refl=estudio(r,asp)*mix(.25,1.,oc);
 vec3 a=base*luzes*mix(.45,1.,ao)+refl*(pau?.035+.35*f:.05+.7*f);
 vec3 b=liga*(estudio(r,liso)*1.05+.22*luzes)*mix(.4,1.,ao);
 vec3 c=mix(a,b,ouro);
 c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 cor=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1.)*forca;
}`
// Tons da madeira iguais aos do Blender: escuro, médio e claro do veio. Nas peças de fórmula, só o do meio vale; o metal vem à parte.
const tones3={
 staunton:{tipo:1,w:[[.38,.16,.042],[.76,.476,.211],[.965,.743,.455]],b:[[.012,.004,.002],[.061,.022,.009],[.184,.079,.032]]},
 entalhe:{tipo:2,w:[[.32,.11,.021],[.64,.35,.13],[.95,.72,.396]],b:[[.029,.009,.004],[.087,.032,.012],[.212,.106,.039]]},
 buxo:{tipo:1,w:[[.36,.16,.05],[.62,.345,.135],[.78,.50,.235]],b:[[.010,.005,.004],[.036,.017,.011],[.085,.040,.024]]},
 catenaria:{tipo:0,w:[0,[.80,.775,.72]],b:[0,[.014,.015,.019]],metal:[.95,.62,.22]},
 nautilus:{tipo:0,w:[0,[.80,.70,.56]],b:[0,[.008,.052,.068]],metal:[.88,.47,.28]},
 // O metal da Cburnett faz as vezes do traço do desenho: preto nas brancas, claro nas pretas.
 cburnett:{tipo:0,w:[0,[.86,.85,.82]],b:[0,[.014,.014,.017]],metal:[.010,.010,.012],metalB:[.80,.79,.76]},
 aurea:{tipo:0,w:[0,[.86,.80,.67]],b:[0,[.040,.016,.072]],metal:[.95,.62,.22]},
 fibonacci:{tipo:0,w:[0,[.90,.70,.40]],b:[0,[.016,.110,.150]],metal:[.82,.32,.10],metalB:[.36,.66,.70]},
 // As mecânicas: cobre, latão, aço, inox, marfim, preto, couro, vidro e olho; por último, a aspereza. A ordem é a de maquina/vapor.py.
 // O mármore: a primeira cor é a do veio. O bronze é todo metal, com a pátina escura nas pretas.
 marmore:{tipo:4,w:[[.40,.41,.42],[.83,.81,.765]],b:[[.46,.44,.41],[.014,.014,.017]]},
 bronze:{tipo:0,w:[0,[.60,.38,.17]],b:[0,[.05,.04,.03]],metal:[.80,.50,.215],metalB:[.15,.112,.082]},
 // Feitas de fotografia: uma textura por peça e por cor, em arte/textura. O número clareia ou escurece a foto.
 vivo:{tipo:5,foto:true,w:[0,[1.12,1.1,1.06]],b:[0,[1.5,1.5,1.55]]},
 barroco:{tipo:5,foto:true,w:[0,[1.12,1.1,1.06]],b:[0,[1.5,1.5,1.55]]},
 ebano:{tipo:5,foto:true,w:[0,[1.12,1.1,1.06]],b:[0,[1.5,1.5,1.55]]},
 jacaranda:{tipo:5,foto:true,w:[0,[1.12,1.1,1.06]],b:[0,[1.5,1.5,1.5]]},
 brasa:{tipo:5,foto:true,w:[0,[1.12,1.12,1.12]],b:[0,[1.5,1.5,1.5]]},
 lapis:{tipo:5,foto:true,w:[0,[1.12,1.12,1.12]],b:[0,[1.4,1.4,1.5]]},
 vapor:{tipo:3,w:[0,[.74,.27,.12]],b:[0,[.06,.066,.08]],
  tintas:[[.80,.29,.13,.22],[.88,.60,.20,.18],[.115,.12,.135,.3],[.74,.75,.77,.12],[1.7,1.6,1.36,.2],[.008,.008,.009,.2],[.030,.018,.014,.25],[.010,.040,.050,.06],[.016,.007,.004,.05]].flat(),
  tintasB:[[.075,.083,.100,.2],[.80,.53,.19,.16],[.30,.115,.06,.32],[.74,.75,.77,.12],[1.7,1.6,1.36,.2],[.008,.008,.009,.2],[.030,.018,.014,.25],[.010,.040,.050,.06],[.016,.007,.004,.05]].flat()}
}
const slab3={tipo:2,w:[[.040,.014,.008],[.062,.022,.012],[.085,.032,.018]]}
const facing3={n:32*Math.PI/180,r:Math.PI/18}
const scene={gl:null,off:false,sets:{},frame:0,anim:null,carry:null,drawn:0}
// Placa de verdade, e não a imitada pelo processador: esse é do motor de análise.
function sceneStart(){
 if(scene.gl||scene.off)return
 const c=document.createElement('canvas');c.id='scene'
 const gl=globalThis.WebGL2RenderingContext&&c.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true,stencil:true})
 const info=gl?.getExtension('WEBGL_debug_renderer_info')
 if(!gl||!globalThis.softScene&&/swiftshader|llvmpipe|software|basic render/i.test(gl.getParameter(info?info.UNMASKED_RENDERER_WEBGL:gl.RENDERER))){scene.off=true;return}
 const prog=gl.createProgram()
 for(const [t,src] of [[gl.VERTEX_SHADER,VERT],[gl.FRAGMENT_SHADER,FRAG]]){const s=gl.createShader(t);gl.shaderSource(s,src);gl.compileShader(s);gl.attachShader(prog,s)}
 gl.linkProgram(prog)
 if(!gl.getProgramParameter(prog,gl.LINK_STATUS)){scene.off=true;return}
 gl.useProgram(prog)
 scene.at={};for(const n of ['at','cam','R','quadro','az','olho','luz','esc','c0','c1','c2','metal','tipo','forca','semente','tinta','foto'])scene.at[n]=gl.getUniformLocation(prog,n)
 gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LESS);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.cullFace(gl.BACK)
 scene.gl=gl;scene.slab=slabMesh(gl)
 $('men').before(c)
 c.addEventListener('webglcontextlost',()=>sceneFail())
 new MutationObserver(paintSoon).observe($('men'),{childList:true,subtree:true,attributes:true,attributeFilter:['class','style']})
 const fit=new ResizeObserver(()=>{measurePane();placeBoard();paintSoon()})
 for(const el of [$('board'),$('desk'),$('left'),document.querySelector('aside')])fit.observe(el)
}
function sceneFail(){scene.off=true;scene.gl=null;$('scene')?.remove();setLens();Object.assign(tilt,front3);placeBoard();if(in3d())draw()}
function meshOf(gl,verts,index,count,pass=12){
 const vao=gl.createVertexArray();gl.bindVertexArray(vao)
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,verts,gl.STATIC_DRAW)
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,index,gl.STATIC_DRAW)
 gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.SHORT,false,pass,0)
 gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,2,gl.UNSIGNED_BYTE,true,pass,6)
 gl.enableVertexAttribArray(2);gl.vertexAttribPointer(2,4,gl.INT_2_10_10_10_REV,true,pass,8)
 if(pass>12){gl.enableVertexAttribArray(3);gl.vertexAttribPointer(3,2,gl.UNSIGNED_SHORT,true,pass,12)}
 return {vao,count}
}
// A espessura do tabuleiro: as quatro laterais da moldura e, por último, o fundo.
function slabMesh(gl){
 const b=new DataView(new ArrayBuffer(20*12)),R=225*256/4,H=-13*256/4,idx=[]
 ;[[0,-1],[1,0],[0,1],[-1,0]].forEach(([nx,ny],i)=>{
  ;[[-1,0],[1,0],[1,H],[-1,H]].forEach(([s,z],j)=>{
   const o=(i*4+j)*12;b.setInt16(o,(nx-ny*s)*R,true);b.setInt16(o+2,(ny+nx*s)*R,true);b.setInt16(o+4,z,true);b.setUint8(o+7,255)
   b.setUint32(o+8,(nx*511&1023)|(ny*511&1023)<<10,true)
  })
  idx.push(...[0,3,2,0,2,1].map(v=>v+i*4))
 })
 ;[[-1,-1],[1,-1],[1,1],[-1,1]].forEach(([x,y],j)=>{const o=(16+j)*12;b.setInt16(o,x*R,true);b.setInt16(o+2,y*R,true);b.setInt16(o+4,H,true);b.setUint8(o+7,255);b.setUint32(o+8,(-511&1023)<<20,true)})
 idx.push(16,17,18,16,18,19)
 return meshOf(gl,b.buffer,new Uint16Array(idx),idx.length)
}
// Uma textura da peça. A placa guarda também as reduções dela, para a peça ao longe não cintilar.
async function skinOf(gl,set,c,t){
 const r=await fetch('arte/textura/'+set+'/'+c+t.toUpperCase()+'.webp?v='+versao);if(!r.ok)throw 0
 const img=await createImageBitmap(await r.blob(),{premultiplyAlpha:'none',colorSpaceConversion:'none'}),x=gl.createTexture()
 gl.bindTexture(gl.TEXTURE_2D,x);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,img);img.close();gl.generateMipmap(gl.TEXTURE_2D)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
 const e=gl.getExtension('EXT_texture_filter_anisotropic');if(e)gl.texParameterf(gl.TEXTURE_2D,e.TEXTURE_MAX_ANISOTROPY_EXT,4)
 return x
}
function sceneSet(set){
 const all=scene.sets
 if(!set)return null
 if(all[set])return all[set].ready?all[set]:null
 const box=all[set]={}
 fetch('arte/malhas/'+set+'.bin?v='+versao).then(r=>r.ok?r.arrayBuffer():Promise.reject()).then(async buf=>{
  const gl=scene.gl;if(!gl)return
  if(tones3[set].foto){box.skin={};await Promise.all([...'wb'].flatMap(c=>[...'kqrbnp'].map(async t=>{box.skin[c+t]=await skinOf(gl,set,c,t)})));if(!scene.gl)return}
  const head=new Uint32Array(buf,4,12),pass=new Uint8Array(buf,3,1)[0]===50?16:12;let at=52
  ;[...'kqrbnp'].forEach((t,i)=>{
   const nv=head[i*2]*pass,ni=head[i*2+1]
   box[t]=meshOf(gl,new Uint8Array(buf,at,nv),new Uint16Array(buf,at+nv,ni),ni,pass);at+=nv+Math.ceil(ni/2)*4
  })
  box.ready=true;paintSoon();scene.after?.()
 }).catch(()=>sceneFail())
 return null
}
function paintSoon(){if(scene.gl&&!scene.frame)scene.frame=requestAnimationFrame(now=>{scene.frame=0;paint3(now)})}
// Uma cena: quais peças, de que conjunto, por qual vista, em que área (frações do lado do tabuleiro) e com quantos pontos.
function render3(men,set,view,area,w,h){
 const gl=scene.gl,u=scene.at,box=sceneSet(set),kind=tones3[set],c=gl.canvas
 if(c.width!==w||c.height!==h){c.width=w;c.height=h}
 gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT|gl.STENCIL_BUFFER_BIT)
 const R=view.R,aw=area.r-area.l,ah=area.b-area.t,az=Math.hypot(R[3]+R[6],R[4]+R[7])||1,ca=(R[4]+R[7])/az,sa=(R[3]+R[6])/az
 gl.uniform4f(u.cam,view.side,view.zoom,view.depth,0);gl.uniformMatrix3fv(u.R,true,R)
 gl.uniform4f(u.quadro,2/aw,2/ah,2*(.5+view.px-area.l)/aw-1,2*(view.mid+view.py-area.t)/ah-1)
 gl.uniform2f(u.az,ca,sa);gl.uniform3f(u.olho,(R[6]*ca-R[7]*sa)*view.depth,-(R[6]*sa+R[7]*ca)*view.depth,R[8]*view.depth)
 const wood=(k,black)=>{const t=k[black?'b':'w'];gl.uniform3fv(u.c0,t[0]||t[1]);gl.uniform3fv(u.c1,t[1]);gl.uniform3fv(u.c2,t[2]||t[1]);gl.uniform1f(u.tipo,k.tipo);gl.uniform3fv(u.metal,black&&k.metalB||k.metal||t[1]);if(k.tintas)gl.uniform4fv(u.tinta,black?k.tintasB:k.tintas)}
 gl.uniform4f(u.luz,0,0,0,0);gl.uniform1f(u.forca,1);gl.uniform1f(u.esc,4);gl.uniform4f(u.at,0,0,0,0);gl.uniform1f(u.semente,2)
 wood(slab3);gl.enable(gl.CULL_FACE);gl.bindVertexArray(scene.slab.vao);gl.drawElements(gl.TRIANGLES,24,gl.UNSIGNED_SHORT,0);gl.disable(gl.CULL_FACE)
 // O fundo só é pintado quando se olha por baixo: de cima, ele cobriria as casas.
 if(R[8]<=0)gl.drawElements(gl.TRIANGLES,6,gl.UNSIGNED_SHORT,48)
 gl.uniform1f(u.esc,1)
 if(!box)return false
 const put3=(p,shade)=>{const m=box[p.t];gl.uniform4f(u.at,p.x/8-.5,p.y/8-.5,p.z,facing3[p.t]||0);gl.uniform1f(u.forca,(shade||1)*p.a);gl.bindVertexArray(m.vao);gl.drawElements(gl.TRIANGLES,m.count,gl.UNSIGNED_SHORT,0)}
 // Sombra no tabuleiro: a peça achatada na direção da luz. Três camadas dão a penumbra. O estêncil deixa cada camada pintar cada ponto uma vez só: onde duas sombras se cruzam, não escurece em dobro.
 // luz: deslocamento, profundidade (um pouco à frente das casas) e escala.
 gl.enable(gl.STENCIL_TEST);gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);gl.depthMask(false)
 ;[[.08,.05,1.07,.34],[.62,.42,1.03,.17],[.86,.6,1,.15]].forEach(([x,y,s,f],i)=>{gl.stencilFunc(gl.GREATER,i+1,255);gl.uniform4f(u.luz,x,y,-.0012*(i+1),s);for(const p of men)put3(p,f)})
 gl.disable(gl.STENCIL_TEST);gl.depthMask(true)
 gl.uniform4f(u.luz,0,0,0,0)
 // As transparentes por último, para deixar ver o que há atrás.
 for(const p of [...men].sort((a,b)=>b.a-a.a)){wood(kind,p.c==='b');if(box.skin)gl.bindTexture(gl.TEXTURE_2D,box.skin[p.c+p.t]);gl.uniform1f(u.semente,p.seed);put3(p)}
 return true
}
function menIn(box){
 return [...box.children].map(el=>{
  const s=el.dataset.m,[x,y]=xy(s)
  return {el,s,c:el.dataset.p[0],t:el.dataset.p[1],x:x+.5,y:y+.5,z:0,seed:(s.charCodeAt(0)*7+s.charCodeAt(1)*3)%11/11,a:el.classList.contains('faded')?.25:el.classList.contains('aheadPiece')?.8:1}
 })
}
function paint3(now=performance.now()){
 if(!scene.gl||!in3d())return
 const men=menIn($('men')),a=scene.anim,c=scene.carry
 let more=false
 if(a){
  const p=men.find(p=>p.s===a.dest),k=Math.min(1,(now-a.t0)/170),e=1-(1-k)**3
  if(p&&k<1){const [x,y]=xy(a.from);p.x=x+.5+(p.x-x-.5)*e;p.y=y+.5+(p.y-y-.5)*e;p.z=a.hop*Math.sin(Math.PI*e);more=true}else scene.anim=null
 }
 if(c){const p=men.find(p=>p.s===c.s);if(p){men.push({...p});p.a=.25;Object.assign(men.at(-1),{x:c.x,y:c.y,z:9})}}
 const k=room3.W*Math.min(devicePixelRatio||1,2),aw=room3.r-room3.l,ah=room3.b-room3.t,s=Math.min(1,Math.sqrt(5e6/(aw*ah*k*k||1)))*k
 scene.drawn++
 if(!render3(men,set3d(),tilt,room3,Math.max(1,Math.round(aw*s)),Math.max(1,Math.round(ah*s)))&&scene.off)return
 if(more)paintSoon()
}
// A prévia da Aparência usa a mesma placa: desenha e copia.
function paintInto(box,set){
 const out=box.querySelector('canvas');if(!scene.gl||!out)return
 const px=out.width=out.height=Math.max(1,Math.round(box.clientWidth*Math.min(devicePixelRatio||1,2)))
 scene.after=()=>{scene.after=null;if(out.isConnected)paintInto(box,set)}
 if(render3(menIn(box.querySelector('.men')),set,{...front3,zoom:1},{l:0,t:0,r:1,b:1},px,px))scene.after=null
 out.getContext('2d').drawImage(scene.gl.canvas,0,0)
 paintSoon()
}
