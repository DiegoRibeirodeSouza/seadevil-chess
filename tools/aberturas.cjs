// Gera vendor/aberturas.json (em português) e vendor/aberturas.en.json (nomes originais, em inglês) a partir de lichess-org/chess-openings (CC0).
// Uso: node tools/aberturas.cjs pasta-com-a.tsv-até-e.tsv
const fs=require('fs'),path=require('path'),vm=require('vm')
const root=path.join(__dirname,'..'),dir=process.argv[2]
const box={};vm.createContext(box)
vm.runInContext(fs.readFileSync(root+'/vendor/chess.js','utf8').replace(/export (const|function|class) /g,'$1 ').replace(/export \{[^}]*\}/g,'')+';this.Chess=Chess',box)
const hash=s=>{let a=0x811c9dc5,b=0x1b873593;for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);a=Math.imul(a^c,16777619);b=Math.imul(b^c,0x5bd1e995);b^=b>>>13}return ((a>>>0)*1048576+((b>>>0)&1048575)).toString(36)}
const family={
"Ruy Lopez":"Abertura Espanhola","Italian Game":"Abertura Italiana","Scotch Game":"Abertura Escocesa","Vienna Game":"Abertura Vienense","Four Knights Game":"Abertura dos Quatro Cavalos","Three Knights Opening":"Abertura dos Três Cavalos","Center Game":"Abertura Central","Center Game Accepted":"Abertura Central Aceita","Queen's Pawn Game":"Abertura do Peão da Dama","King's Pawn Game":"Abertura do Peão do Rei","King's Pawn Opening":"Abertura do Peão do Rei","King's Knight Opening":"Abertura do Cavalo do Rei","Bishop's Opening":"Abertura do Bispo","Queen's Pawn":"Peão da Dama","Queen's Gambit Declined":"Gambito da Dama Recusado","Queen's Gambit Accepted":"Gambito da Dama Aceito","Nimzo-Indian Defense":"Defesa Nimzoíndia","Bogo-Indian Defense":"Defesa Bogoíndia","Queen's Indian Defense":"Defesa Índia da Dama","King's Indian Defense":"Defesa Índia do Rei","King's Indian Attack":"Ataque Índio do Rei","Old Indian Defense":"Defesa Índia Antiga","East Indian Defense":"Defesa Índia Oriental","Pseudo Queen's Indian Defense":"Falsa Índia da Dama","Queen's Indian Accelerated":"Índia da Dama Acelerada","Slav Indian":"Índia Eslava","Semi-Slav Defense":"Defesa Semieslava","Semi-Slav Defense Accepted":"Defesa Semieslava Aceita","Rat Defense":"Defesa do Rato","Lion Defense":"Defesa do Leão","Elephant Gambit":"Gambito do Elefante","Hippopotamus Defense":"Defesa do Hipopótamo","Kangaroo Defense":"Defesa do Canguru","Vulture Defense":"Defesa do Abutre","English Orangutan":"Orangotango Inglês","Formation":"Formação","Petrov's Defense":"Defesa Petrov","Pterodactyl Defense":"Defesa do Pterodáctilo","St. George Defense":"Defesa São Jorge"}
// [feminino, masculino]
const adj={Classical:'Clássica|Clássico',Modern:'Moderna|Moderno',Exchange:'das Trocas',Advance:'do Avanço',Closed:'Fechada|Fechado',Open:'Aberta|Aberto','Half-Open':'Semiaberta|Semiaberto',Normal:'Normal',Old:'Antiga|Antigo',New:'Nova|Novo',Accelerated:'Acelerada|Acelerado',Delayed:'Retardada|Retardado',Deferred:'Adiada|Adiado',Accepted:'Aceita|Aceito',Declined:'Recusada|Recusado',Reversed:'Invertida|Invertido',Symmetrical:'Simétrica|Simétrico',Orthodox:'Ortodoxa|Ortodoxo',Quiet:'Tranquila|Tranquilo',Positional:'Posicional',Traditional:'Tradicional',Double:'Dupla|Duplo',Central:'Central',Center:'Central',Main:'Principal',Dragon:'do Dragão',Fianchetto:'do Fianchetto',Wing:'da Ala',Knight:'do Cavalo',Knights:'dos Cavalos',Bishop:'do Bispo',Bishops:'dos Bispos',Queen:'da Dama',King:'do Rei',Pawn:'do Peão',Pawns:'dos Peões',Rook:'da Torre',Retreat:'da Retirada',Romantic:'Romântica|Romântico',Neoclassical:'Neoclássica|Neoclássico','Neo-Classical':'Neoclássica|Neoclássico',Semi:'Semi',Hungarian:'Húngara|Húngaro',Polish:'Polonesa|Polonês',Spanish:'Espanhola|Espanhol',Italian:'Italiana|Italiano',French:'Francesa|Francês',English:'Inglesa|Inglês',Scotch:'Escocesa|Escocês',Dutch:'Holandesa|Holandês',Vienna:'Vienense',Yugoslav:'Iugoslava|Iugoslavo',Russian:'Russa|Russo',Czech:'Tcheca|Tcheco',Austrian:'Austríaca|Austríaco',Swedish:'Sueca|Sueco',Norwegian:'Norueguesa|Norueguês',Danish:'Dinamarquesa|Dinamarquês',Latvian:'Letã|Letão',Slav:'Eslava|Eslavo','Semi-Slav':'Semieslava|Semieslavo',Sicilian:'Siciliana|Siciliano',Scandinavian:'Escandinava|Escandinavo',Indian:'Índia|Índio',Catalan:'Catalã|Catalão',Portuguese:'Portuguesa|Português',Mexican:'Mexicana|Mexicano',Australian:'Australiana|Australiano',Irish:'Irlandesa|Irlandês',German:'Alemã|Alemão',American:'Americana|Americano',Argentine:'Argentina|Argentino',Brazilian:'Brasileira|Brasileiro',Bulgarian:'Búlgara|Búlgaro',Romanian:'Romena|Romeno',Ukrainian:'Ucraniana|Ucraniano',Swiss:'Suíça|Suíço',Belgian:'Belga',Finnish:'Finlandesa|Finlandês',Estonian:'Estoniana|Estoniano',Icelandic:'Islandesa|Islandês',Canadian:'Canadense',Chinese:'Chinesa|Chinês',Basque:'Basca|Basco',Berlin:'Berlinense',London:'de Londres',Moscow:'de Moscou',Leningrad:'de Leningrado',Warsaw:'de Varsóvia',Prague:'de Praga',Paris:'de Paris',Viennese:'Vienense',Crocodile:'do Crocodilo',Arctic:'Ártica|Ártico','Neo-Grünfeld':'Neogrünfeld',Stonewall:'Stonewall',Hedgehog:'do Ouriço',Lion:'do Leão','Poisoned':'Envenenada|Envenenado',Early:'Antecipada|Antecipado',Long:'Longa|Longo',Short:'Curta|Curto',Big:'Grande',Little:'Pequena|Pequeno',Semi_:'',Restricted:'Restrita|Restrito',Mainline:'Principal'}
const fixed={"King's English":'Inglesa do Rei',"Queen's English":'Inglesa da Dama','Accelerated Panov':'Panov Acelerado','Accelerated London':'de Londres Acelerado','Modern Exchange':'Moderna das Trocas','Swiss Cheese':'do Queijo Suíço','Hungarian Dragon':'do Dragão Húngaro',"King's Knight's":'do Cavalo do Rei','Four Knights':'dos Quatro Cavalos','Two Knights':'dos Dois Cavalos','Three Knights':'dos Três Cavalos','Four Pawns':'dos Quatro Peões','Three Pawns':'dos Três Peões','Two Pawns':'dos Dois Peões',"King's Pawn":'do Peão do Rei',"Queen's Pawn":'do Peão da Dama',"King's Knight":'do Cavalo do Rei',"Queen's Knight":'do Cavalo da Dama',"King's Bishop":'do Bispo do Rei',"Queen's Bishop":'do Bispo da Dama','Poisoned Pawn':'do Peão Envenenado',"King's Indian":'Índia do Rei',"Queen's Indian":'Índia da Dama','Old Indian':'Índia Antiga',"King's":'do Rei',"Queen's":'da Dama',"Bishop's":'do Bispo','Nimzo-Indian':'Nimzoíndia','Bogo-Indian':'Bogoíndia','Anglo-Indian':'Anglo-Índia','St. Petersburg':'São Petersburgo','Fried Liver':'do Fígado Frito','Accelerated Dragon':'do Dragão Acelerado','Fishing Pole':'da Vara de Pesca'}
const kinds={Variation:['Variante',0],Variations:['Variantes',0],Defense:['Defesa',0],Gambit:['Gambito',1],Attack:['Ataque',1],Line:['Linha',0],System:['Sistema',1],Countergambit:['Contragambito',1],Opening:['Abertura',0],Game:['Partida',0],Formation:['Formação',0],Counterattack:['Contra-ataque',1],Trap:['Armadilha',0],Sacrifice:['Sacrifício',1],Invitation:['Convite',1]}
const san=s=>s.replace(/\b([KQRN])(?=[a-h]?x?[a-h][1-8])/g,(_,c)=>({K:'R',Q:'D',R:'T',N:'C'})[c])
function words(s,male){
 for(const [k,v] of Object.entries(fixed).sort((a,b)=>b[0].length-a[0].length))if(s===k||s.startsWith(k+' '))return [v,words(s.slice(k.length).trim(),male)].filter(Boolean).join(' ')
 const [w,...rest]=s.split(' ')
 if(!w)return ''
 const t=Object.hasOwn(adj,w)?adj[w].split('|'):[w.replace(/'s$/,'')]
 return [t[male]||t[0],words(rest.join(' '),male)].filter(Boolean).join(' ')
}
function part(p){
 p=p.replace(/(\D)\d$/,'$1')
 if(/^with /.test(p))return 'com '+(p.includes('Max Lange')?'a Defesa Max Lange':san(p.slice(5).replace('.. ','…').replace(' and ',' e ')))
 if(/^Main Line$/i.test(p))return 'Linha principal'
 if(/ Main Line$/.test(p))return 'Linha principal '+words(p.slice(0,-10),0)
 let m=p.match(/^(.*?)\s*\b(Variations?|Defense|Gambit|Attack|Line|System|Countergambit|Opening|Game|Formation|Counterattack|Trap|Sacrifice)((?: (?:Accepted|Declined|Deferred|Reversed|Delayed|Accelerated))*)$/)
 if(!m)return san(words(p,0))
 const [kind,male]=kinds[m[2]]
 return san([kind,words(m[1],male),words(m[3].trim(),male)].filter(Boolean).join(' '))
}
function translate(name){
 const [head,...tail]=name.split(': ')
 const bits=head.split(', '),h=[family[bits[0]]||part(bits[0]),...bits.slice(1).map(part)]
 return [h.join(', '),tail.join(': ').split(', ').filter(Boolean).map(part).join(', ')].filter(Boolean).join(' · ').replace('Variantes Moderna','Variantes Modernas')
}
function gerar(arquivo,nomear){
const names=[],index=new Map(),out=[]
for(const f of 'abcde')for(const row of fs.readFileSync(path.join(dir,f+'.tsv'),'utf8').trim().split('\n').slice(1)){
 const [eco,name,pgn]=row.split('\t'),b=new box.Chess()
 for(const m of pgn.split(' '))if(!/^\d+\./.test(m)&&!b.move(m))throw Error(pgn)
 const label=eco+nomear(name)
 if(!index.has(label)){index.set(label,names.length);names.push(label)}
 out.push(hash(b.fen().split(' ').slice(0,2).join(' '))+' '+index.get(label).toString(36))
}
fs.writeFileSync(root+'/vendor/'+arquivo,JSON.stringify({names:names.join('|'),positions:out.join('|')}))
console.log(out.length,names.length,new Set(out.map(s=>s.split(' ')[0])).size)
if(process.argv[3])for(let i=0;i<names.length;i+=+process.argv[3])console.log(names[i])
}
gerar('aberturas.json',translate)
// O mesmo separador do português: a página corta o nome em " · " para achar a família.
gerar('aberturas.en.json',name=>name.replace(/: /g,' · '))
