<div align="center">

<img src="icones/icone-512.png" width="150" alt="Ícone do Seadevil Chess: um cavalo de mármore branco com cabresto dourado">

# Seadevil Chess

**Uma mesa de estudo de xadrez completa para Linux: analisar, treinar, jogar e guardar, numa janela só e rápida.**

[Baixar](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) · [Read in English](README.md) · [Manual](docs/MANUAL.md) · [Créditos](docs/TERCEIROS.md)

</div>

![Análise de Kasparov x Topalov, 1999, com as peças Barroco](docs/img/analise.webp)

O Seadevil Chess é um programa de xadrez de **Diego Ribeiro de Souza**. Ele analisa com o Stockfish no seu computador, acha os erros das suas partidas, transforma esses erros em exercícios e joga no Lichess ou com um amigo, por um link. Não tem anúncio, não pede conta, não coleta dados, e a análise funciona sem internet.

O português do Brasil é o idioma oficial. Há também uma versão completa em inglês no mesmo programa, em **Configurações → English version**.

## Em três dimensões, a um clique

![A mesma partida no tabuleiro 3D](docs/img/tres-analise.webp)

Gire, incline e aproxime o tabuleiro com o mouse ou com o cubo de navegação. A análise, as setas e as notas dos lances acompanham.

| | | |
|:-:|:-:|:-:|
| ![Barroco](docs/img/3d-barroco.webp) | ![Vivo](docs/img/3d-vivo.webp) | ![Vapor](docs/img/3d-vapor.webp) |
| **Barroco** | **Vivo** | **Vapor** |
| ![Mármore](docs/img/3d-marmore.webp) | ![Fibonacci](docs/img/3d-fibonacci.webp) | ![Bronze](docs/img/3d-bronze.webp) |
| **Mármore** | **Fibonacci** | **Bronze** |

### Ou com o visual clássico

| | |
|:-:|:-:|
| ![Peças Cburnett com as setas do motor](docs/img/cburnett.webp) | ![Peças Cburnett em 3D](docs/img/cburnett-3d.webp) |

As conhecidas peças Cburnett, no plano e numa versão 3D feita para este programa.

## 41 conjuntos de peças

![Seis dos conjuntos planos](docs/img/conjuntos.webp)

30 foram feitos para este programa, 12 podem ser usados em 3D, e há 12 paletas de tabuleiro, no claro ou no escuro.

## O que ele faz

**Analisar**
- Stockfish ou qualquer motor UCI. As primeiras setas aparecem em cerca de um décimo de segundo e se aprofundam enquanto você olha.
- Relatório da partida: precisão, lances brilhantes, erros, fases e o ponto em que ela mudou.
- Revisão guiada, que pergunta antes de contar. Ameaças. Variantes, comentários e PGN.
- Análise mais funda, com vários motores dividindo o trabalho.

![Relatório da partida](docs/img/relatorio.webp)

**Treinar**
- Os seus próprios erros, que voltam na hora certa por repetição espaçada (FSRS).
- Repertório de aberturas, 100 mil táticas, corrida contra o relógio, coordenadas e finais básicos.

**Jogar**
- Contra o computador, inclusive com o Maia, que joga lances parecidos com os de gente.
- No Lichess, com conversa, lance antecipado e revanche. Toda ajuda do motor fica travada enquanto você joga com uma pessoa.
- Com um amigo, por link, ao vivo ou por correspondência. O amigo não precisa de conta nem instala nada. Você pode montar o [seu servidor de convites](docs/CONVITES.md).
- Crazyhouse, com Fairy-Stockfish e CrazyAra.

![Crazyhouse: as peças capturadas esperam na reserva e podem voltar](docs/img/crazyhouse.webp)

*Crazyhouse: as peças capturadas esperam na reserva, e aqui o melhor lance do motor é soltar uma delas.*

**Guardar**
- Bases com as suas partidas do Lichess e do Chess.com, torneios transmitidos e os seus arquivos PGN.
- Consulta de aberturas nas suas bases e tabelas de finais Syzygy.

**Ir além**
- Duelos e torneios entre motores.
- Professor por inteligência artificial, opcional, que vê o seu tabuleiro, pelo Claude ou pelo Codex. Ele confere com o motor antes de afirmar.
- Cópias de segurança diárias e um arquivo único que leva tudo para outro computador.

## Instalar

No Debian, no Ubuntu e em sistemas parecidos, baixe o `.deb` da [versão mais nova](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) e rode:

```sh
sudo apt install ./seadevil-chess_0.46.1_all.deb
```

Precisa do Python 3.11 ou mais novo e de um navegador atual. Com o Chrome ou o Chromium, ele abre em janela própria. O Stockfish é recomendado, e versões mais fortes podem ser baixadas por dentro do programa.

Ele é feito e testado no Debian 13. Outros sistemas podem funcionar, mas não foram testados.

### Rodar pelo código

```sh
git clone https://github.com/DiegoRibeirodeSouza/seadevil-chess
cd seadevil-chess
python3 build.py
python3 gambito.py --janela
```

Não há nada para compilar nem para instalar com pip ou npm: o programa é a biblioteca padrão do Python mais uma página HTML autônoma. Por dentro, ele ainda atende pelo primeiro nome, *Gambito*.

## Os seus dados ficam com você

Partidas, treino e ajustes ficam em `~/.local/share/gambito`. O programa só atende no seu próprio computador. Ele usa a internet quando você pede: para baixar partidas ou motores, consultar uma tabela de finais, jogar ou falar com o professor.

## Participar

Avisos de erro e ideias são bem-vindos em [Issues](https://github.com/DiegoRibeirodeSouza/seadevil-chess/issues). Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

Copyright © 2026 Diego Ribeiro de Souza. Software livre, sob a [GNU GPL, versão 3 ou posterior](LICENSE), sem garantia. Peças, letras, ícones e bibliotecas de outros autores conservam as próprias licenças, todas nos [créditos](docs/TERCEIROS.md). Desenvolvido com o auxílio do Claude e do Codex.

Sem ligação com o Lichess, o Chess.com ou o Stockfish.
