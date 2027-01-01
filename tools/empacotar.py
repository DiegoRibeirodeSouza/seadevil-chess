#!/usr/bin/env python3
"""Gera pacotes/seadevil-chess_VERSAO_all.deb. Uso: python3 tools/empacotar.py

Até a 0.28 o programa se chamava Gambito. O pacote novo toma o lugar do antigo, mas a pasta, o atalho e o ícone
conservam o nome de arquivo: o ícone fixado na barra e a janela aberta durante a troca dependem dele.

Não precisa de senha e não instala nada. Cada pacote entregue tem número próprio: para gerar outro, suba versao.py.
"""
from email.utils import formatdate
from pathlib import Path
import gzip, os, shutil, subprocess, sys, tempfile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from versao import VERSAO

PROGRAMA = 'gambito anotacoes aula bases caixa casa chaves clube convite copias correio diagnostico diario encontros equipe estatisticas estudo idioma jogar lichess maquinas mestres motores pacotes parecer ponte professor programa regras retrato sites tabelas torneio treino uci versao'.split()
DADOS = ['Gambito.html', 'Gambito.en.html', 'amigo.html', 'idiomas/servidor.en.json', 'vendor/aberturas.json', 'vendor/aberturas.en.json', 'vendor/syzygy.json', 'vendor/livro.json', 'vendor/livro-crazyhouse.json']
# As peças de madeira e o tabuleiro 3D. Faltando uma imagem, o pacote não sai.
DADOS += ['arte/%s/%s/%s%s.webp' % (v, c, cor, t) for v, cs in (('2d', ('staunton', 'entalhe', 'catenaria', 'nautilus', 'buril', 'vapor', 'marmore', 'bronze', 'vivo', 'barroco', 'egito', 'porcelana', 'fossa', 'sertao', 'buxo', 'ebano', 'jacaranda', 'brasa', 'lapis', 'regente', 'salao', 'alphadia', 'skaknew', 'mpchess')), ('3d', ('staunton', 'entalhe'))) for c in cs for cor in 'wb' for t in 'KQRBNP'] + ['arte/3d/casas.webp', 'arte/3d/moldura.webp']
DADOS += ['arte/malhas/%s.bin' % c for c in ('staunton', 'entalhe', 'catenaria', 'nautilus', 'aurea', 'fibonacci', 'cburnett', 'vapor', 'marmore', 'bronze', 'vivo', 'barroco', 'buxo', 'ebano', 'jacaranda', 'brasa', 'lapis')]
DADOS += ['arte/textura/%s/%s%s.webp' % (c, cor, t) for c in ('vivo', 'barroco', 'ebano', 'jacaranda', 'brasa', 'lapis') for cor in 'wb' for t in 'KQRBNP']
LICENCAS = ['CBURNETT.txt', 'PECAS.txt', 'LPPL.txt', 'FSRS.txt', 'LUCIDE.txt', 'OFL.txt', 'SCALACHESS.txt']

CONTROLE = '''Package: seadevil-chess
Version: %s
Architecture: all
Maintainer: Diego Ribeiro de Souza <seadevil-chess@localhost>
Homepage: https://github.com/DiegoRibeirodeSouza/seadevil-chess
Installed-Size: %d
Depends: python3 (>= 3.11), xdg-utils, zstd, libarchive13t64 | libarchive13
Recommends: stockfish, libnotify-bin, python3-gi, gir1.2-secret-1
Suggests: google-chrome-stable | chromium
Conflicts: gambito
Replaces: gambito
Provides: gambito
Section: games
Priority: optional
Description: estudo de xadrez com análise por Stockfish
 Analisa partidas, treina erros, finais, aberturas e tática, guarda bases de
 partidas e joga no Lichess ou com um amigo, por convite. Funciona no navegador, em janela própria, e não
 depende da internet para analisar.
 .
 Partidas, treino e ajustes ficam na pasta pessoal de cada usuário e não são
 tocados ao atualizar ou remover o pacote.
'''
ATALHO = '''[Desktop Entry]
Type=Application
Version=1.0
Name=Seadevil Chess
GenericName=Estudo de xadrez
GenericName[en]=Chess study
Comment=Analisar partidas de xadrez e treinar
Comment[en]=Analyse chess games and train
Exec=seadevil-chess %%f
Icon=gambito
Terminal=false
StartupNotify=false
StartupWMClass=%s
Categories=Game;BoardGame;
MimeType=application/vnd.chess-pgn;application/x-chess-pgn;application/x-chess-fen;
Keywords=xadrez;chess;stockfish;lichess;pgn;gambito;
'''
# Nome que o Chrome dá à janela aberta por --app neste endereço. Liga a janela ao ícone.
CLASSE = '127.0.0.1'
COMANDO = '#!/bin/sh\nexec /usr/bin/python3 -B /usr/share/gambito/gambito.py --janela "$@"\n'
DIREITOS = '''Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Seadevil Chess
Source: https://github.com/DiegoRibeirodeSouza/seadevil-chess

Files: *
Copyright: 2026 Diego Ribeiro de Souza
License: GPL-3+
 Programa livre: pode ser redistribuído e modificado nos termos da Licença
 Pública Geral GNU, versão 3 ou posterior, publicada pela Free Software
 Foundation. Vem sem nenhuma garantia. No Debian, o texto completo está em
 /usr/share/common-licenses/GPL-3.
Comment: As peças, letras, ícones e bibliotecas de outros autores conservam as
 próprias licenças. Autores e textos em licencas/ e em docs/TERCEIROS.md.

Files: vendor/chess.js
Copyright: 2022 Jeff Hlywa
License: BSD-2-Clause
 Texto no cabeçalho do código, dentro de Gambito.html e de Gambito.en.html.
'''
DEPOIS = '''#!/bin/sh
set -e
if [ "$1" = configure ] && command -v py3compile >/dev/null; then py3compile -p seadevil-chess /usr/share/gambito; fi
'''
ANTES = '''#!/bin/sh
set -e
if command -v py3clean >/dev/null; then py3clean -p seadevil-chess; fi
'''


def montar(raiz):
    def por(destino, conteudo, modo=0o644):
        f = raiz / destino
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(conteudo if isinstance(conteudo, bytes) else conteudo.encode())
        f.chmod(modo)
    for n in PROGRAMA:por('usr/share/gambito/%s.py' % n, (RAIZ / (n + '.py')).read_bytes())
    for n in DADOS:por('usr/share/gambito/' + n, (RAIZ / n).read_bytes())
    por('usr/bin/seadevil-chess', COMANDO, 0o755)
    por('usr/bin/gambito', COMANDO, 0o755)
    por('usr/share/applications/gambito.desktop', ATALHO % CLASSE)
    from PIL import Image
    for t in (16, 24, 32, 48, 64, 128, 256, 512):
        f = raiz / ('usr/share/icons/hicolor/%dx%d/apps/gambito.png' % (t, t))
        f.parent.mkdir(parents=True)
        Image.open(RAIZ / 'icones' / ('icone-pequeno-256.png' if t < 48 else 'icone-512.png')).resize((t, t), Image.LANCZOS).save(f, optimize=True)
        f.chmod(0o644)
    por('usr/share/doc/seadevil-chess/MANUAL.md', (RAIZ / 'docs/MANUAL.md').read_bytes())
    por('usr/share/doc/seadevil-chess/MANUAL.en.md', (RAIZ / 'docs/MANUAL.en.md').read_bytes())
    por('usr/share/doc/seadevil-chess/TERCEIROS.md', (RAIZ / 'docs/TERCEIROS.md').read_bytes())
    por('usr/share/doc/seadevil-chess/copyright', DIREITOS)
    for n in LICENCAS:por('usr/share/doc/seadevil-chess/licencas/' + n, (RAIZ / 'vendor' / n).read_bytes())
    historia = 'seadevil-chess (%s) stable; urgency=low\n\n  * Novidades: https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases\n\n -- Diego Ribeiro de Souza <seadevil-chess@localhost>  %s\n' % (VERSAO, formatdate(localtime=True))
    por('usr/share/doc/seadevil-chess/changelog.gz', gzip.compress(historia.encode(), 9, mtime=0))
    tamanho = sum(f.stat().st_size for f in raiz.rglob('*') if f.is_file()) // 1024 + 1
    por('DEBIAN/control', CONTROLE % (VERSAO, tamanho))
    por('DEBIAN/postinst', DEPOIS, 0o755)
    por('DEBIAN/prerm', ANTES, 0o755)
    somas = ''.join(subprocess.run(['md5sum', str(f.relative_to(raiz))], cwd=raiz, check=True, capture_output=True, text=True).stdout
                    for f in sorted((raiz / 'usr').rglob('*')) if f.is_file())
    por('DEBIAN/md5sums', somas)
    for d in [raiz, *raiz.rglob('*')]:
        if d.is_dir():d.chmod(0o755)


def main():
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / 'pacotes'
    alvo = pasta / ('seadevil-chess_%s_all.deb' % VERSAO)
    if alvo.exists():sys.exit('%s já existe. Suba o número em versao.py para gerar outro.' % alvo.name)
    if (RAIZ / 'docs/MANUAL.md').read_text().split('\n')[0] != '# Seadevil Chess ' + VERSAO:sys.exit('O manual ainda traz outra versão.')
    subprocess.run([sys.executable, '-B', str(RAIZ / 'build.py')], check=True)
    pasta.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        montar(Path(t) / 'g')
        subprocess.run(['desktop-file-validate', str(Path(t) / 'g/usr/share/applications/gambito.desktop')], check=True)
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(Path(t) / 'g'), str(alvo)], check=True, stdout=subprocess.DEVNULL)
    print(alvo, '%d KB' % (alvo.stat().st_size // 1024))


if __name__ == '__main__':main()
