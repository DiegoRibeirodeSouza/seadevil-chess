#!/usr/bin/env python3
"""Tabelas de finais Syzygy, de três a cinco peças. Com elas o motor sabe o resultado exato desses finais.

Os arquivos vêm do servidor do Lichess. A lista vendor/syzygy.json guarda o tamanho e a impressão
digital de cada um, publicadas em github.com/niklasf/syzygy-tables.info. Quem lê as tabelas é o motor.
"""
import hashlib, json, os, shutil, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from bases import avisar, executar, pasta, pedir

ORIGEM = os.environ.get('GAMBITO_SYZYGY') or 'https://tablebase.lichess.ovh/tables/standard/'
PASTAS = {'.rtbw': '3-4-5-wdl/', '.rtbz': '3-4-5-dtz/'}


def lista():
    return json.loads(Path(os.environ.get('GAMBITO_SYZYGY_LISTA') or Path(__file__).resolve().parent / 'vendor' / 'syzygy.json').read_text())


def local():
    return pasta() / 'finais'


def pronta():
    """A pasta, quando todos os arquivos já chegaram e foram conferidos."""
    d = local()
    return d if (d / 'pronta').is_file() else None


def estado():
    return dict(pronta=bool(pronta()), tamanho=sum(t for t, _ in lista().values()))


def apagar():
    shutil.rmtree(local(), ignore_errors=True)


def tarefa_baixar():
    itens, d = lista(), local()
    d.mkdir(exist_ok=True)
    # O que já chegou inteiro numa tentativa anterior não é baixado de novo.
    falta = {n: v for n, v in itens.items() if not (d / n).is_file() or (d / n).stat().st_size != v[0]}
    total = sum(t for t, _ in itens.values())
    feito, trava, avisado, parar = total - sum(t for t, _ in falta.values()), threading.Lock(), 0, threading.Event()
    if shutil.disk_usage(d).free < (total - feito) * 1.2 + 5e8:raise ValueError('Não há espaço suficiente no disco.')

    def um(nome):
        nonlocal feito, avisado
        if parar.is_set():return
        try:
            tamanho, sha = falta[nome]
            conta, parcial, veio = hashlib.sha256(), d / (nome + '.parcial'), 0
            with pedir(ORIGEM + PASTAS[nome[-5:]] + nome, prazo=60) as r, open(parcial, 'wb') as saida:
                while not parar.is_set() and (parte := r.read(1 << 17)):
                    veio += len(parte)
                    if veio > tamanho:break
                    saida.write(parte)
                    conta.update(parte)
                    with trava:
                        feito += len(parte)
                        if time.monotonic() - avisado > .3:
                            avisado = time.monotonic()
                            avisar(fase='Baixando tabelas de finais', feito=feito, total=total)
            if parar.is_set():return
            if conta.hexdigest() != sha:raise ValueError('Uma tabela não confere com a original. Tente baixar de novo.')
            os.replace(parcial, d / nome)
        except BaseException:
            parar.set()
            raise

    # Os menores primeiro: uma falha de conexão aparece logo.
    with ThreadPoolExecutor(3) as grupo:
        for r in [grupo.submit(um, n) for n in sorted(falta, key=lambda n: falta[n][0])]:r.result()
    (d / 'pronta').write_text('%d\n' % len(itens))
    avisar(fim=True, aviso='Tabelas de finais prontas. Os motores já as usam.')


if __name__ == '__main__':executar(dict(baixar=tarefa_baixar), 'servidor das tabelas')
