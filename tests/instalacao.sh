#!/bin/bash
# Ensaia o pacote numa cópia descartável do sistema: instalar, atualizar com a janela aberta, voltar, encerrar e remover.
# Nada é gravado no sistema real, não pede senha e não usa a internet. Precisa do que o tests/navegador.py precisa.
# Uso: bash tests/instalacao.sh
AQUI=$(cd "$(dirname "$0")" && pwd)
S=$(mktemp -d); export S AQUI
trap 'chmod -R u+rwx "$S" 2>/dev/null; rm -rf "$S"' EXIT
mkdir "$S/deb" "$S/proj"; cp -r "$AQUI"/../{*.py,docs,idiomas,src,amigo,vendor,arte,icones,tools} "$S/proj/"
for v in 9001 9002 9003; do
 sed -i "s/VERSAO = .*/VERSAO = '$v'/" "$S/proj/versao.py"; sed -i "1s/.*/# Seadevil Chess $v/" "$S/proj/docs/MANUAL.md"
 python3 -B "$S/proj/tools/empacotar.py" "$S/deb" >/dev/null || exit 1
done
parte(){
 export P=$1 O=$S/$1; mkdir -p "$O"
 # O administrador de ensaio não pode mexer no que é do administrador real: a estrutura de pastas é refeita.
 for d in usr etc var; do mkdir -p "$O/$d.u"; (cd /$d; Q=.; [ $d = var ] && Q="./lib/dpkg ./lib/apt ./cache ./log ./lib/shells.state"; find $Q -type d -readable -print0 2>/dev/null | (cd "$O/$d.u"; xargs -0 mkdir -p)); done
 V=$O/var.u; (cd /var/lib/dpkg; cp -r status available triggers info diversions statoverride "$V/lib/dpkg/" 2>/dev/null)
 # O programa instalado de verdade, com o nome novo ou o antigo, não existe na cópia: sai da lista de pacotes e, depois de montar, das pastas.
 rm -f "$V"/lib/dpkg/info/{gambito,seadevil-chess}.*; perl -00 -ni -e 'print unless /^Package: (gambito|seadevil-chess)$/m' "$V/lib/dpkg/status"
 mkdir -p "$V"/cache/apt/archives/partial "$V"/lib/apt/lists/partial "$V"/log/apt "$V"/cache/debconf
 touch "$V"/lib/dpkg/{lock,lock-frontend,triggers/Lock} "$V"/lib/apt/lists/lock "$V"/cache/apt/archives/lock "$V"/cache/debconf/{passwords,config,templates}.dat "$V"/log/apt/{term,history}.log "$V"/log/dpkg.log
 cp /var/lib/apt/extended_states "$V/lib/apt/" 2>/dev/null
 timeout 100 unshare -Urmnpf --kill-child --mount-proc bash -c '
set -e; M=$O/m; mkdir -p $M/{usr,etc,var,tmp,dev,proc,run,root,opt,sys}
for d in usr etc var; do mkdir -p $O/$d.w; mount -t overlay o -o lowerdir=/$d,upperdir=$O/$d.u,workdir=$O/$d.w,userxattr $M/$d; done
rm -rf "${M:?}"/usr/share/{gambito,doc/gambito,doc/seadevil-chess} "$M"/usr/bin/{gambito,seadevil-chess} "$M"/usr/share/applications/gambito.desktop "$M"/usr/share/icons/hicolor/*/apps/gambito.*
for l in bin sbin lib lib64; do ln -s usr/$l $M/$l; done
mount --rbind /dev $M/dev; mount -t proc p $M/proc; mount --bind -o ro /opt $M/opt
mkdir $M/tmp/deb; cp $S/deb/* $M/tmp/deb/; [ $P != renomear ] || cp $AQUI/../pacotes/gambito_0.28_all.deb $M/tmp/deb/; cp $AQUI/instalacao.py $M/tmp/
/usr/sbin/ip link set lo up
exec /usr/sbin/chroot $M /usr/bin/env -i PATH=/tmp/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/tmp/casa LANG=C.UTF-8 DEBIAN_FRONTEND=noninteractive python3 -B /tmp/instalacao.py $P'
 r=$?; [ $r = 0 ] && echo "$P OK" || echo "$P FALHOU"; return $r
}
# A troca de nome precisa do último pacote chamado Gambito, que não vai no repositório.
PARTES='pacote atualizar encerrar queda'; if [ -e "$AQUI/../pacotes/gambito_0.28_all.deb" ]; then PARTES="$PARTES renomear"; else echo 'renomear pulado: falta pacotes/gambito_0.28_all.deb'; fi
for x in $PARTES; do (parte $x >"$S/$x.txt" 2>&1; echo $? >"$S/$x.cod") & done; wait
ruim=0; for x in $PARTES; do cat "$S/$x.txt"; [ "$(cat "$S/$x.cod")" = 0 ] || ruim=1; done; exit $ruim
