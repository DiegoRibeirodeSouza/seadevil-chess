#!/usr/bin/env python3
"""Junta só o que o servidor de convites precisa. Uso: python3 tools/pacote_convites.py [destino.tar.gz]

Nada do Seadevil pessoal entra: nem partidas, nem conta, nem chave. Como instalar: docs/CONVITES.md.
"""
import io, sys, tarfile, time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from versao import VERSAO

ARQUIVOS = ['clube.py', 'regras.py', 'bases.py', 'versao.py', 'amigo.html', 'docs/CONVITES.md', 'vendor/CBURNETT.txt', 'vendor/OFL.txt']
SERVICO = '''[Unit]
Description=Convites do Seadevil Chess
After=network.target

[Service]
ExecStart=/usr/bin/python3 -B /opt/seadevil-convites/clube.py --porta 8017 --proxy
Environment=SEADEVIL_CONVITES=/var/lib/seadevil-convites
DynamicUser=yes
StateDirectory=seadevil-convites
StateDirectoryMode=0700
Restart=on-failure
MemoryMax=256M
CPUQuota=50%
TasksMax=600
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
NoNewPrivileges=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_UNIX
IPAddressDeny=any
IPAddressAllow=localhost
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictNamespaces=yes
LockPersonality=yes
SystemCallFilter=@system-service

[Install]
WantedBy=multi-user.target
'''


def main():
    saida = Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / 'pacotes' / ('seadevil-convites-%s.tar.gz' % VERSAO))
    with tarfile.open(saida, 'w:gz') as t:
        def poe(nome, dados):
            i = tarfile.TarInfo('seadevil-convites/' + nome)
            i.size, i.mode, i.mtime = len(dados), 0o644, int(time.time())
            t.addfile(i, io.BytesIO(dados))
        for nome in ARQUIVOS:poe(nome.rsplit('/', 1)[-1], (RAIZ / nome).read_bytes())
        poe('seadevil-convites.service', SERVICO.encode())
    print(saida)


if __name__ == '__main__':main()
