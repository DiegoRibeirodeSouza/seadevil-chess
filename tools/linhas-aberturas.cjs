// Gera vendor/aberturas-lances.json: os lances até cada posição de vendor/aberturas.json, na mesma ordem.
// Uso: node tools/linhas-aberturas.cjs achadas.json   (achadas: {código da posição: [lances em SAN]})
// Cada linha começa com quantos lances repete da anterior (base 36) e segue com os outros, por casas. A promoção vai em maiúscula.
const fs=require('fs'),path=require('path'),vm=require('vm'),root=path.join(__dirname,'..'),box={};vm.createContext(box)
vm.runInContext(fs.readFileSync(root+'/vendor/chess.js','utf8').replace(/export (const|function|class) /g,'$1 ').replace(/export \{[^}]*\}/g,'')+';this.Chess=Chess',box)
const hash=eval(fs.readFileSync(root+'/tools/aberturas.cjs','utf8').match(/const hash=(.*)/)[1]),known=JSON.parse(fs.readFileSync(process.argv[2]))
let was=[],n=0;const out=[]
for(const row of JSON.parse(fs.readFileSync(root+'/vendor/aberturas.json')).positions.split('|')){
 const h=row.split(' ')[0],line=known[h];if(!line){out.push('');continue}
 const b=new box.Chess(),moves=line.map(s=>{const m=b.move(s);if(!m)throw Error(line.join(' '));return m.from+m.to+(m.promotion||'').toUpperCase()})
 if(hash(b.fen().split(' ').slice(0,2).join(' '))!==h)throw Error('Posição trocada: '+line.join(' '))
 let k=0;while(k<moves.length&&moves[k]===was[k])k++
 out.push(k.toString(36)+moves.slice(k).join(''));was=moves;n++
}
fs.writeFileSync(root+'/vendor/aberturas-lances.json',JSON.stringify(out.join('|')));console.log(n,'de',out.length,fs.statSync(root+'/vendor/aberturas-lances.json').size)
