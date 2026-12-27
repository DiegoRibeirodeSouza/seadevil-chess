"""Análise de muitas posições de uma vez, com vários motores trabalhando ao mesmo tempo.

Um motor com sete linhas de cálculo repete boa parte do trabalho entre elas. Quatro motores de uma linha, cada um com
um trecho da partida, chegam à mesma qualidade em menos da metade do tempo.
"""
import os, queue, threading, time
from pathlib import Path
import uci


def nucleos():
    """Núcleos de verdade. O segundo fio de cada núcleo, quando existe, rende pouco para um motor de xadrez."""
    vistos = set()
    for d in Path('/sys/devices/system/cpu').glob('cpu[0-9]*/topology'):
        try:vistos.add(((d / 'physical_package_id').read_text(), (d / 'core_id').read_text()))
        except OSError:pass
    fios = os.cpu_count() or 2
    return min(len(vistos), fios) if vistos else max(1, fios // 2)


# Um motor por núcleo. Cada um ocupa cerca de 150 MB, só enquanto a partida é analisada.
LUGARES = max(1, min(6, nucleos()))
MEMORIA, TRECHO, PARADO = 48, 6, 5


class Equipe:
    def __init__(self):
        self.lock, self.motores, self.usada = threading.Lock(), [], time.monotonic()

    def rodar(self, exe, preparo, inicial, lances, indices, ms, entregar, cancelado):
        """Mede as posições pedidas e entrega cada resposta assim que chega: (índice, resposta do motor)."""
        with self.lock:
            if cancelado():raise InterruptedError('Pedido cancelado')
            ajustes, humano = preparo.get('ajustes') or {}, preparo.get('humano')
            # Quem limitou as linhas de cálculo do motor quer poupar o computador.
            quer = next((v for k, v in ajustes.items() if k.lower() == 'threads'), None)
            lugares = max(1, min(LUGARES, quer if type(quer) is int else LUGARES, -(-len(indices) // 2)))
            leves = {**{k: v for k, v in ajustes.items() if k.lower() not in ('threads', 'hash')}, 'Threads': 1, 'Hash': MEMORIA}
            if not self.motores:
                self.motores.append(uci.Engine())
                self.motores[0].numero = 1
            if lugares > 1 and not humano:
                # Só depois de aberto o motor diz se aceita dividir. Os de rede pesada trabalham melhor sozinhos.
                self.motores[0].pronto(exe, leves)
                tem = {n.lower() for n in self.motores[0].options}
                if 'threads' not in tem or tem & {'centi_cpuct_init', 'weightsfile'}:lugares = 1
            if lugares == 1 or humano:lugares, leves = 1, ajustes
            while len(self.motores) < lugares:self.motores.append(uci.Engine())
            for n, m in enumerate(self.motores):m.numero = n + 1
            # Trechos seguidos e de trás para a frente: o motor chega a cada posição já sabendo o que vem depois dela.
            trechos, saida, parar = queue.SimpleQueue(), queue.SimpleQueue(), threading.Event()
            for k in range(0, len(indices), TRECHO):trechos.put(indices[k:k + TRECHO][::-1])

            def trabalhar(motor):
                try:
                    while not parar.is_set():
                        try:trecho = trechos.get_nowait()
                        except queue.Empty:break
                        for i in trecho:
                            r = motor.search(exe, inicial, ms, 1, -1, inicial, lances[:i], None, parar.is_set, None, leves, humano)
                            saida.put((i, r))
                except InterruptedError:parar.set()
                except Exception as e:saida.put((None, e))
                saida.put(None)

            fios = [threading.Thread(target=trabalhar, args=(m,), daemon=True) for m in self.motores[:lugares]]
            for f in fios:f.start()
            falta, erro = len(fios), None
            try:
                while falta:
                    try:x = saida.get(timeout=.05)
                    except queue.Empty:x = ()
                    if x is None:falta -= 1
                    elif x and x[0] is None:
                        erro = x[1]
                        parar.set()
                    elif x and not parar.is_set():entregar(*x)
                    if not parar.is_set() and cancelado():parar.set()
                if erro:raise erro
                if parar.is_set():raise InterruptedError('Pedido cancelado')
            finally:
                parar.set()
                for f in fios:f.join(3)
                self.usada = time.monotonic()

    def soltar(self, parado=PARADO):
        """Devolve a memória. Entre a primeira passada e a conferência dos erros, os motores esperam abertos."""
        if not self.motores or not self.lock.acquire(blocking=False):return
        try:
            if time.monotonic() - self.usada >= parado:self.fechar()
        finally:self.lock.release()

    def fechar(self):
        for m in self.motores:m.close()
        self.motores = [m for m in self.motores if m.process]
