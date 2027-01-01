# Seadevil Chess 0.51

**Autor:** Diego Ribeiro de Souza

Estúdio de xadrez em português, com versão em inglês ([guide in English](MANUAL.en.md)). A primeira abertura mostra um estudo da Italiana após 4...Cf6. A sessão seguinte abre na posição em que você parou, se o navegador permitir armazenamento local.

## Instalar e atualizar

Baixe o pacote `.deb` mais novo em [Releases](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases). O mesmo comando instala e atualiza:

```sh
sudo apt install ./seadevil-chess_0.51_all.deb
```

- Abra pelo ícone **Seadevil Chess**, no menu de aplicativos. Com o Chrome como navegador padrão, ele abre em janela própria. Em outro navegador, abre numa aba.
- Fechar a janela encerra o programa em cerca de 20 segundos. Se houver download, exame de partidas ou partida contra outra pessoa em andamento, ele espera terminar. Um torneio entre motores é interrompido e continua de onde parou quando você quiser.
- Arquivos `.pgn` podem ser abertos pelo gerenciador de arquivos: botão direito, **Abrir com**, Seadevil.
- Pode instalar uma versão nova com o Seadevil aberto. Um aviso oferece **Atualizar agora** e a partida continua de onde estava.
- O pacote troca só o programa. Partidas, estudos, preferências, treino, motores e conta ficam em `~/.local/share/gambito`. O navegador guarda só o tabuleiro em andamento e uma cópia de reserva. Remover o pacote não apaga nada disso.
- Na primeira abertura de cada versão, os estudos, as preferências, o treino e as bases com as suas partidas são copiados para `~/.local/share/gambito/copias`. Ficam as três últimas cópias.
- Além disso, há uma cópia por dia de uso, das últimas sete, em `copias/dias`.
- **Arquivo → Guardar cópia completa…** junta tudo o que é seu num arquivo só, na pasta Downloads: estudos, preferências, treino, torneios e bases. Serve para guardar num pendrive ou levar para outro computador. **Restaurar cópia completa…** traz de volta. A chave da conta Lichess fica de fora; no outro computador, entre de novo.
- Para voltar a uma versão, instale o pacote dela com `sudo apt install --allow-downgrades ./seadevil-chess_VERSÃO_all.deb`.
- Para remover: `sudo apt remove seadevil-chess`.
- Até a versão 0.28 o programa se chamava **Gambito**. Instalar este pacote remove o antigo e fica no lugar dele, com os mesmos dados. Alguns nomes internos continuam: a pasta `~/.local/share/gambito`, o arquivo `gambito.py`, a página `Gambito.html` e a ligação `gambito` no Claude e no Codex.
- O número da versão aparece em **Ajuda → Sobre o Seadevil Chess** e em **Preferências**.
- Se algo der errado, **Ajuda → Diagnóstico do programa…** confere os dados, os motores e o espaço em disco, e mostra as falhas anotadas. Nada é enviado: um botão copia o texto para você mandar a quem for ajudar.

## Para começar

Pelo ícone, não é preciso mais nada. Sem instalar, abra Gambito.html no Firefox ou Chromium atual. O arquivo é autônomo, funciona sem internet e inclui regras, peças, fontes e um motor didático de busca limitada. Para jogar, use **Jogar**, na coluna à esquerda. Escolha computador, dois jogadores no mesmo aparelho ou análise livre. Você pode partir da posição inicial ou de qualquer posição já aberta. Você pode jogar sem relógio ou escolher um tempo por jogador. A análise livre não usa relógio. Os quatro níveis são aproximados e não correspondem a ratings oficiais.

## Onde fica cada coisa

**No alto, a barra de menus** (some em telas de celular): Arquivo, Editar, Jogar, Análise, Treinar, Configurações e Ajuda. Ela reúne o que está espalhado pelos botões e mostra os atalhos. Pelo teclado, use as setas, Enter e Esc. Em **Ajuda** ficam os atalhos e o **Sobre**, com a versão, os créditos e as licenças.

- **À esquerda**, as seções: Início, Análise, Jogar, Treino, Partidas, Estudos, Estatísticas e Diário. Menos Análise e Jogar, todas abrem em página inteira. O tabuleiro fica guardado por trás: **Tabuleiro**, no alto, ou Esc volta a ele, com a partida pausada como estava. Embaixo, Aparência e Preferências. O tempo de análise por posição, numa régua de 0,25 s a 2 min, o som das peças e o fundo claro ou escuro ficam em Preferências. De fábrica, todo lance soa com uma batida só; **Batidas: Variadas** devolve as duas da captura e do roque.
- Nas partidas do Lichess, clique no **nome de um jogador** para abrir o perfil dele no site.
- **No centro**, o tabuleiro, com os jogadores, as peças a mais de cada lado e os relógios.
- **À direita**, de cima para baixo: avaliação e sugestões do motor, nome da abertura, notação, gráfico, botões para percorrer a partida e quatro ferramentas. Ao lado do nome da abertura ficam a consulta às bases, importar, exportar e salvar.
- **Na notação**, variantes e comentários aparecem abaixo do lance a que pertencem, como em livro. Clique em qualquer lance, inclusive dentro de uma variante, para ir até ele. Os botões de avançar seguem a linha em que você está.
- O gráfico aparece abaixo da notação depois de **Analisar partida**. Veja **Gráfico da partida**.

O **símbolo do Seadevil**, no alto da coluna, leva a um tabuleiro novo, em análise livre. O estudo que estava aberto vai para os recentes, em Estudos.

**Ctrl+K**, ou **Procurar** no alto, acha qualquer comando, partida, estudo ou abertura pelo nome. Digite, escolha com as setas e aperte Enter.

Cada seção e cada treino têm uma cor própria, a mesma em todo o programa.

O programa abre no tabuleiro. Em **Preferências**, dá para escolher que ele abra no Início.

## Idioma

O português é o idioma oficial: o programa abre nele. Para usar em inglês, vá em **Configurações → English version** ou em **Preferências → Idioma · Language**. A troca é na hora e mantém a partida, os estudos e as preferências. **Settings → Português (Brasil)** volta.

Em inglês mudam os menus, os avisos, os nomes das aberturas, a notação (K, Q, R, B e N) e o idioma do professor. Continuam em português os nomes dos conjuntos de peças e o que você mesmo escreveu. Durante uma partida contra outra pessoa, a troca fica desligada.

## Início: uma posição por vez

O Início mostra uma posição e pergunta o que você faria. Não há relógio nem dica. Com as suas partidas baixadas em **Partidas**, ela costuma sair delas.

- Mova a peça no tabuleiro. Só então aparecem as respostas lado a lado: o seu lance de agora, o que você jogou antes, o de um mestre, quando houver, e o do motor, cada um com a nota.
- Toque em uma resposta para ver como a partida seguiu. As setas do teclado e a roda do mouse passam os lances.
- Escreva uma frase, se quiser. A posição volta em 7, 30 e 90 dias, para ver se a ideia ficou. As frases ficam em **Seu caderno**, mais abaixo.
- **Hoje, se quiser** lembra até três coisas: a correspondência em que é a sua vez, o treino do dia, a última partida.

## Seu jogo: onde você perde pontos

O botão **Seu jogo**, no alto do Início, abre o retrato do seu jogo, com filtro por ritmo e por período:

- **Dias seguidos** mostra a constância do último meio ano: quanto mais forte o verde, mais atividade naquele dia. Contam treino, partida e análise. Não depende de partidas baixadas.
- **O que mais pesa** traz até três conclusões, cada uma com o número em que se apoia e um botão que leva às partidas ou ao treino.
- **Quanto cada lance custa, por fase** compara abertura (até o lance 10), meio-jogo e final (até seis peças, sem contar reis e peões).
- **Precisão ao longo do tempo** é uma média móvel. Passe o ponteiro para ver cada partida.
- **Aberturas** mostra quantos pontos você faz com cada uma. Clique para ver as partidas.

Fase e precisão dependem de partidas avaliadas: as que você pediu para o Lichess analisar e as examinadas em **Treino**. A tela diz quantas são. Resultado, abertura e relógio usam todas.

## Analisar uma partida

1. Abra a partida: solte o arquivo sobre a janela, cole com **Ctrl+V** direto no tabuleiro ou use o botão de importar. Se o arquivo tiver várias partidas, aparece uma lista com busca. O estudo que estava aberto vai para **Recentes**, em Estudos.
2. Clique em **Analisar partida**. O Seadevil passa por todos os lances e confere com mais tempo os que parecem erro.
3. Abaixo da notação aparece a precisão de cada lado. Num lance ruim, a mesma linha mostra qual era o melhor. Clique nele para explorar.
4. **Relatório** mostra a precisão, quantos lances de cada tipo cada lado fez, a perda média e os momentos em que a partida mudou.
5. **Treinar lances**, no relatório, volta à posição antes de cada erro e pede um lance melhor. Outro lance quase tão bom também é aceito. O estudo não é alterado.
6. **Rever com perguntas** faz a revisão ao contrário: para em até oito momentos decisivos e pergunta o que você jogaria, sem dizer se ali houve erro ou acerto. Se o lance custar caro, você pode tentar de novo ou ver a resposta. No fim, compara o seu lance, o da partida (seta vermelha) e o melhor (seta verde). O botão aparece no relatório, no fim da partida, no Início e ao lado de cada partida sua.

**H**, ou **Análise → O que gente do meu nível jogaria**, abre uma linha abaixo das sugestões com os lances mais prováveis para uma pessoa do nível escolhido, de 1100 a 1900, e a porcentagem de cada um. Serve para achar armadilhas e para entender em que erro o adversário costuma cair. Usa a Maia, que se baixa na lista de motores. A linha some durante partidas, treinos e exercícios.

**X** ou o triângulo ao lado das setas mostra a ameaça: o que o adversário faria se fosse a vez dele.

As marcas usam a chance de vitória: ?! para perda de 5 pontos, ? para 10 e ?? para 15. Por isso, perder um peão numa posição já ganha não conta como erro grave.

### Aprofundar

A análise comum leva cerca de um quinto de segundo por lance e acha os erros da maior parte das partidas. Nos finais, há erros que só aparecem com cálculo longo. **Aprofundar análise**, no fim do Relatório ou no menu **Análise**, refaz a partida com mais tempo. O botão diz quanto deve demorar.

### Nota de cada lance

Depois da análise, cada lance recebe uma nota, no relatório e num selo sobre a peça:

- **Livro**: ainda dentro de uma abertura conhecida.
- **Brilhante** (!!): entrega material de propósito, é o melhor ou quase o melhor lance, e a posição não estava ganha de qualquer jeito. É raro.
- **Melhor lance**, **Excelente** (perde até 2 pontos na chance de vitória) e **Bom** (até 5).
- **Imprecisão** (?!), **Erro** (?) e **Erro grave** (??).

O selo sai em **Análise → Selo do lance no tabuleiro**.

### Corrigir a notação

- **Ctrl+Z** desfaz e **Ctrl+Y** refaz: lances, comentários, desenhos e cortes. O que apaga algo mostra também um botão **Desfazer**.
- **Botão direito** num lance da notação abre as opções dele: anotar, promover a variante, torná-la principal, copiar até ali e apagar dali em diante. **Delete** faz o último.
- **Editar → Apagar todas as variantes** e **Apagar todas as anotações** limpam a partida inteira.

### Imprimir

**Arquivo → Imprimir ou salvar em PDF…** monta uma folha com os lances, os comentários e diagramas dos momentos principais.

## Gráfico da partida

- A altura é a chance de vitória, como no Lichess: a parte clara é vantagem das brancas e a escura, das pretas. À esquerda ficam os valores em peões; embaixo, o número do lance.
- **Clique** para ir a um lance. **Segure e arraste** para percorrer a partida. Ao passar o mouse, aparecem o lance, a avaliação e, nos erros, o lance melhor.
- As linhas tracejadas separam **Abertura**, **Meio-jogo** e **Final**, pela mesma conta do Lichess. No crazyhouse as partes são por número de lance.
- As bolinhas laranja são erros e as vermelhas, erros graves.
- O botão no canto, ou **Relatório**, abre o gráfico grande, com a posição de cada lance ao lado e a precisão de cada lado por fase. Aponte uma contagem de erros para destacar só aqueles lances.
- **Análise → Gráfico da partida** esconde ou mostra o gráfico.

As fases do Início usam uma conta mais simples, feita para muitas partidas, e podem diferir um pouco das do gráfico.

## Contra a máquina

Durante a partida há quatro comandos, também no menu **Jogar**:

- **Voltar lance** desfaz o seu último lance e a resposta. O tempo gasto não volta.
- **Dica** mostra primeiro a peça e, no segundo aperto, o lance.
- **Propor empate**: a máquina aceita se estiver bem pior ou, depois do lance 20, se ninguém tiver vantagem. Se recusar, espere cinco lances para propor de novo.
- **Desistir** pede confirmação e registra o resultado no PGN.

Durante a partida, as sugestões do motor somem da tela. Voltam quando ela termina.

A partida terminada, com pelo menos seis lances de cada lado, é guardada sozinha em **Partidas**, na base **Contra a máquina**. De lá, ela entra no Início e no treino dos seus erros.

No fim, **Jogar de novo** troca as cores. Antes de começar, escolha **qual motor** joga contra você, entre os instalados. A **força do adversário** é uma régua, de 400 a 3200 pontos, de 50 em 50, para os motores que sabem imitar força. Abaixo de 1320 você também escolhe como ele fica mais fraco: **Pensa menos** ou **Comete descuidos**. De 1320 para cima, quem imita a força é o próprio Stockfish. Abaixo disso, o Seadevil faz o motor pensar raso e às vezes escolher um lance pior; os degraus foram medidos em partidas entre eles. Os pontos seguem a escala dos motores e servem de comparação, não valem como rating do Lichess. Com relógio, só a **força máxima** administra o próprio tempo; as outras respondem em até um segundo.

## Crazyhouse

No crazyhouse, a peça que você captura muda de cor, vai para o seu **bolso** e pode voltar ao tabuleiro no lugar de um lance. Peão não entra na primeira nem na última fileira, e peão promovido volta a ser peão quando é capturado.

1. Abra **Arquivo → Tabuleiro novo de crazyhouse**, ou escolha **Crazyhouse** em **Jogar → Nova partida**. Um PGN ou uma posição de crazyhouse, inclusive do Lichess, já abre na variante certa.
2. Na primeira vez, a tela oferece os motores da variante. Baixe o **Fairy-Stockfish** (61 MB). O **CrazyAra** (75 MB) é opcional.
3. Os bolsos ficam nas faixas acima e abaixo do tabuleiro. Clique numa peça e na casa, ou arraste.

Nas sugestões, uma peça dentro de um anel colorido significa "solte esta peça aqui". Na notação, `C@f3` é cavalo solto em f3 e `P@e6` é peão solto em e6.

- **Fairy-Stockfish** responde na hora e aceita a régua de força para jogar contra você. **CrazyAra** pensa por rede neural e leva cerca de um segundo para a primeira sugestão. Num duelo curto neste computador, com um segundo por lance, venceu as seis partidas. Para trocar quem analisa, clique no nome do motor.
- Funcionam como no xadrez comum: análise, setas, ameaça, relatório, treino dos erros da partida aberta, treinar posição, jogar contra o computador, dois motores, montar posição, estudos, PGN e o professor.
- As marcas de erro usam a mesma conta do xadrez comum. No crazyhouse a avaliação sobe e desce muito mais, então confie mais nos `??` do que nos `?!`.
- As suas partidas de crazyhouse ficam em bases próprias, com explorador, busca, treino dos erros e números. Em **Início**, a caixa **Partidas de** troca entre xadrez comum e crazyhouse. Ali as fases são contadas em lances (1 a 10, 11 a 25, 26 em diante), porque no crazyhouse não há final.
- **Torneio** tem a opção **Crazyhouse**, com 25 aberturas próprias e os dois motores da variante.
- Não valem no crazyhouse: Maia, tabelas de finais, nomes de aberturas, repertório, tática e finais básicos. Para jogar pela internet, veja **Jogar no Lichess**.
- Não há regra dos 50 lances nem empate por falta de material, como no Lichess.

## Montar uma posição e levar o tabuleiro para fora

**Arquivo → Montar posição** serve para trazer um diagrama de livro ou de apostila. Arraste as peças ou escolha uma e clique nas casas; o botão direito apaga. Diga quem joga e quem ainda pode rocar. Se a posição for impossível, a tela diz por quê. Depois, **Analisar** ou **Jogar daqui**.

**Arquivo → Copiar imagem do tabuleiro** copia o tabuleiro como está na tela, com as setas, para colar num documento ou numa conversa. **Copiar posição (FEN)** copia a posição em texto.

## Bases de partidas e conta Lichess

Precisa do Seadevil aberto pelo iniciador (`python3 gambito.py`). Aberto direto pelo arquivo, esta parte fica desligada.

- **Partidas**, na coluna à esquerda, baixa os torneios transmitidos pelo Lichess, mês a mês, baixa as partidas de qualquer jogador do Lichess e aceita um PGN de qualquer tamanho do seu computador. Procure por jogador, torneio, abertura ou ano. Nas suas partidas há filtros de cor, resultado, ritmo, erro grave e derrota no tempo. O tabuleiro ao lado mostra a posição final da partida sob o ponteiro.
- **O cilindro ao lado do nome da abertura**, ou a tecla **B**, mostra o que já foi jogado na posição do tabuleiro, com vitórias, empates e derrotas. Clique num lance para jogá-lo ou numa partida para abri-la no mesmo ponto. As bases são consultadas até o lance 20.
- **Mestres · Lichess** consulta mais de um milhão de partidas de mestres pela internet, sem conta. **Jogadores · Lichess** exige conta. Enquanto uma delas estiver escolhida, a posição do tabuleiro é enviada ao Lichess.
- Em **Jogadores · Lichess**, a segunda lista escolhe o nível: todos, uma faixa ou **Meu nível**, tirado do rating da sua conta. Assim você vê o que gente da sua força joga ali.
- **Análises prontas do Lichess**, em **Análise** ou em **Preferências**: o Lichess guarda milhões de posições já analisadas, principalmente de aberturas. Quando ele tem a posição, com o número de variantes que você pediu, a avaliação aparece quase na hora, marcada **Lichess** e com a profundidade. O seu motor continua e assume se for mais fundo. Vem desligado, porque a posição do tabuleiro é enviada ao Lichess, sem a sua conta. Não vale no crazyhouse nem durante partidas contra outra pessoa.
- **Entrar com Lichess** abre o site deles. O Seadevil não vê a senha. Para baixar partidas, não pede permissão extra. Para jogar, pede uma: a de jogar partidas. Depois, um botão busca suas partidas novas. **Sair** cancela a autorização.

As bases e a autorização ficam em `~/.local/share/gambito`, fora da cópia de segurança dos estudos. A cópia completa leva as bases, mas nunca a autorização. O arquivo `conta.json` não deve ser compartilhado. Bases em formato .duckdb, do En Croissant, não são lidas.

### Baixar todas as partidas de um jogador

Em **Partidas → Partidas de um jogador**, escolha **Lichess** ou **Chess.com**, escreva o nome e peça **200**, **1.000** ou **Todas**. As partidas são públicas: não é preciso conta.

- O Lichess manda cerca de 25 partidas por segundo. O Chess.com entrega um arquivo por mês e costuma ser mais rápido.
- Pode interromper: o que chegou fica guardado, e pedir de novo continua dali. O botão ao lado de cada base busca só as novas, e **Completar com as antigas** traz o resto da sua conta.
- Xadrez comum e crazyhouse vão para bases separadas. As outras variantes ficam de fora.

### Partidas de máquinas

Em **Partidas**, **Grandes mestres e aberturas** baixa partidas da PGN Mentor, só do jogador ou da abertura que você escolher: Morphy, Capablanca, Fischer, Gambito do Rei e centenas de outros. A lista aparece quando você clica em **Ver jogadores e aberturas** e traz primeiro a abertura que está no tabuleiro. O que você já tem em outra base de gente não entra de novo, mesmo com o nome escrito de outro jeito; partidas com menos de três lances ficam de fora. Tudo vai para uma base só, **Mestres · PGN Mentor**, que o explorador soma às outras e que você pode excluir quando quiser.

Em **Partidas**, a lista **Partidas de máquinas** baixa bases dos sites que testam motores: **CCRL 40/15** (50.000 partidas), **CCRL Blitz**, **CEGT Blitz** e **Fishtest** (10.000 cada) e **TCEC** (todas).

- **Escolher** muda o limite: por quantidade, por data ou por espaço no disco. A janela diz antes quantas partidas são e quanto ocupam. Contam sempre as mais novas.
- Acima de 500 mil partidas fica só a contagem dos lances: o explorador funciona, mas as partidas não abrem.
- **Atualizar** refaz a base com as mais novas, dentro do mesmo limite: ela não cresce sozinha. A lixeira descarta cada uma e devolve o espaço.
- No explorador, tecla **B**, elas ficam em um grupo separado das partidas de pessoas. A Fishtest só entra se for escolhida, porque suas aberturas são desequilibradas de propósito.
- A abertura costuma ser imposta por quem organiza. Os primeiros lances mostram a escolha do livro, não a do motor.

## Convidar um amigo

Em **Jogar**, clique em **Convidar um amigo**, escolha o ritmo, as cores e o nome que ele vai ver. O Seadevil cria um link. O amigo abre no celular ou no computador e joga pelo navegador, sem conta e sem instalar nada. A página dele fala português ou inglês, conforme o aparelho.

- O link vale na internet quando há um servidor configurado em **Servidor de convites**. Você pode montar o seu: veja [CONVITES.md](CONVITES.md). Sem servidor, é um ensaio: o link só abre neste computador.
- Você pode fechar a janela do link e analisar enquanto espera. O tabuleiro abre sozinho quando o amigo entra. O convite sai do ar se você fechar o Seadevil.
- Há relógio, empate, conversa, revanche com cores trocadas e, se o outro sumir por 60 segundos na vez dele, **Reivindicar vitória**.
- **A análise fica travada até o fim**, como no Lichess. Depois, a partida vira um estudo comum. O amigo pode baixar o PGN.
- Só xadrez comum, de 3 + 2 a 30 + 0.

### Por correspondência

Na mesma janela, troque **Agora** por **Por correspondência**: cada lado tem de 1 a 14 dias por lance e ninguém precisa ficar com o programa aberto. Também não há conta: o amigo guarda o próprio link de volta, que abre a partida em qualquer aparelho dele.

- A lista fica em **Jogar › Partidas por correspondência**, com de quem é a vez e quanto tempo resta. O Seadevil avisa quando o amigo joga, se estiver aberto.
- É sempre **sem motor**. A análise continua livre para todo o resto, mas se recusa a calcular as posições daquela partida até ela acabar. É uma trava do Seadevil: ela não vê outros programas.
- **Tabuleiro ao lado** abre um segundo tabuleiro na coluna, para você experimentar lances e respostas sem mexer na partida. Cada ramo vira uma linha guardada. Quando o adversário joga o que você previu, a linha continua dali; as outras saem. Nenhum motor é consultado e nada vai para o adversário. Ele também aparece nas partidas contra o computador, e não abre em partidas ao vivo contra outra pessoa.
- Fechar a partida só a guarda. Quem deixa o prazo passar perde por tempo.
- O servidor de convites precisa estar na versão que aceita correspondência. Se não estiver, a janela avisa.

## Jogar no Lichess

Precisa do iniciador e de uma conta no Lichess. Clique em **Jogar** e em **Jogar no Lichess**. Na primeira vez, autorize no site deles, mesmo que já tenha entrado para baixar partidas.

- **Alguém do meu nível** procura um adversário. O Lichess não aceita ritmos mais curtos que 5 + 5 ou 8 + 0 na procura feita por programas como este. **Um amigo** manda um desafio pelo nome da conta. **Computador** joga contra a máquina do próprio Lichess.
- A partida é amistosa, a não ser que você escolha **Valendo rating**.
- Os desafios que você receber aparecem na mesma janela enquanto o Seadevil estiver ligado ao Lichess. Se ela estiver fechada, um aviso leva até lá. Desafios por correspondência ou de variantes que o Seadevil não joga também aparecem, com **Abrir no site** e **Recusar**.
- **Conta suspensa:** o Lichess impede de jogar por um tempo quem cancela, não começa ou abandona partidas. O Seadevil diz quanto falta.
- **Durante a partida o Seadevil desliga os motores, o relatório, as bases, as tabelas de finais, os treinos e o professor, em todas as abas.** O nome da abertura também some. O Lichess proíbe qualquer ajuda e pode fechar a conta de quem usa. A trava vale no programa, não só na tela, e continua se você recarregar a página ou reabrir o Seadevil. Ela não alcança outros programas abertos no computador.
- **O adversário saiu?** A tela avisa e conta o tempo que falta para você poder reivindicar. Vencido o prazo, na vez dele aparecem **Reivindicar vitória** e **Ficar com o empate**. Quem decide o prazo é o Lichess: 2 minutos nas partidas rápidas e 5 nas clássicas, menos se ele fechou a janela de propósito ou está perdendo por muito. Se for a sua vez, faça o lance primeiro.
- **Primeiro lance**: contra alguém da procura aberta, o Lichess cancela a partida se um dos dois demorar cerca de meio minuto para começar. A tela mostra a contagem.
- **Pedir para voltar** pede ao adversário que deixe refazer o lance. Contra o computador, volta na hora.
- **Empate**: o Lichess só aceita outra proposta dez jogadas depois da anterior. Se a posição se repetir três vezes, o botão vira **Reivindicar empate**. Sem isso, a partida continua.
- Se a internet cair, o Seadevil tenta reconectar sozinho. O relógio do Lichess continua andando.
- **Algo estranho numa partida?** O arquivo `lichess-partidas.log`, na pasta dos dados (**Ajuda → Diagnóstico do programa → Abrir a pasta dos dados**), guarda lances, relógios, avisos do Lichess e respostas aos seus pedidos. Não guarda nomes, conversa nem o endereço da partida, e não sai do computador sozinho.
- No fim, a análise volta. Basta voltar um lance, mexer numa peça ou ligar o motor: setas, avaliação e variantes já funcionam. **Analisar desde o início** examina a partida toda.
- **A partida entra sozinha em Partidas**, na base da sua conta, alguns segundos depois de terminar. O Lichess leva um instante para publicá-la; se demorar mais de um minuto, o Seadevil avisa, e **Buscar partidas novas** resolve.

### Conversa e revanche

- A **Conversa** aparece ao lado do tabuleiro durante a partida e continua depois dela. Há frases prontas em inglês, com a tradução ao parar o mouse em cima. Durante a partida, **Esconder** vale também para as próximas, e o botão conta as mensagens novas. Depois dela, vale só para aquela.
- Se vocês estavam conversando, a conversa segue aberta quando você começa a analisar.
- O Lichess descarta, sem avisar, mensagens quase iguais às suas duas últimas (até "oi" e "ok", e mesmo que a anterior tenha sido em outra partida) e mais de cinco em dez segundos. O Seadevil avisa antes de enviar, com o tempo de espera, e devolve o texto. As frases prontas podem repetir.
- Se aparecer "não disse por quê", o Lichess recebeu a mensagem e não a publicou. Tente escrever pelo site: se lá também não sair, a restrição é da conta.
- No fim, **Pedir revanche** envia o mesmo ritmo com as cores trocadas. O botão de revanche do Lichess é reservado ao site e ao aplicativo deles, então o seu adversário recebe um desafio comum. Se foi ele quem pediu, aparece **Jogar revanche**, mesmo que você já esteja analisando.

- **O adversário ainda está lá?** Ao lado do botão de revanche aparece se ele está online no Lichess, se já joga outra partida ou se saiu. O Lichess não conta que página a pessoa está vendo: "online" não garante que ela ainda olhe a sua partida. Com um amigo por convite, o aviso é exato: diz se ele ainda está na partida.
- A linha com esse aviso continua na tela durante a análise, com **Pedir revanche** e **Conversa**. **Fechar** a retira.

### Crazyhouse no Lichess

Na mesma janela, escolha **Crazyhouse**. Valem a procura, o desafio a um amigo, o computador do Lichess, a revanche e os desafios recebidos. As peças do bolso também aceitam lance antecipado.

- Na procura aberta valem os mesmos ritmos do xadrez comum. Há pouca gente nesses ritmos, então pode demorar.
- Desafiando alguém pelo nome, valem também 3 + 2, 5 + 0 e 5 + 3.

Partidas por correspondência e as outras variantes só abrem no site.

## Roque

Leve o rei duas casas, como sempre, ou clique no rei e depois na torre, ou na torre e depois no rei. Arrastar uma até a outra também vale. Em **Preferências**, **Roque clicando no rei e na torre** desliga essa forma.

## Estatísticas

Na coluna à esquerda. Usa todas as suas partidas da base escolhida, com filtro de ritmo e de período, em cinco abas:

- **Resumo**: o que os resultados já mostram, pizzas, rating ao longo do tempo, qualidade em cada fase e uma tabela mês a mês.
- **Raio-x**: pontos fortes e fracos, sempre ao lado dos seus adversários. Mostra a vantagem desperdiçada, a resistência em posição ruim, o castigo dos erros do outro, se um erro puxa outro e as posições em que só um lance serve.
- **Lances**: qualidade de cada lance, mapa das casas em que as peças param ou erram, lances iguais aos do motor, tempo, estilo e como as partidas terminam.
- **Aberturas**: resultado de cada uma, quanto você varia e **quanto do xadrez você já jogou**.
- **Hábitos**: hora, dia, partidas seguidas, depois de vencer ou perder, força do adversário.

O programa só chama de conclusão a diferença que dificilmente seria acaso. Os outros números aparecem, mas sem conclusão. Qualidade, raio-x e mapa de erros dependem de partidas avaliadas; a tela diz quantas são.

**Ver uma abertura.** No álbum das aberturas, clique em um nome. Um tabuleiro pequeno passa os lances sozinho; pause, volte, avance, vire ou escolha uma variante. Ao lado de cada uma está quantas vezes você a jogou. **Abrir na análise** leva a linha para o tabuleiro grande. Algumas variantes raras ainda não têm os lances. A ordem mostrada é uma das possíveis.

## Diário

Um caderno por dia, na coluna à esquerda. Escreva o que quiser, com tabuleiros tirados da partida, e diga como você estava. O que você jogou e treinou aparece junto, sozinho.

- **Anotar no diário**, no tabuleiro, escreve sem sair da partida.
- As conversas, apresentações e aulas do professor são guardadas aqui. Você pode acrescentar a sua observação, mudar ou apagar.
- **Professor no diário** tem duas chaves: uma deixa ele guardar as aulas; a outra deixa ele ler. Uma anotação **particular** ele nunca lê.
- Procure por palavra, filtre pelo professor ou por partidas e salve tudo em texto.

O diário fica só neste computador e entra na cópia completa.

## Professor

O botão **Professor**, embaixo da notação, abre uma conversa ao lado do tabuleiro. O professor vê a posição, confere os cálculos com o motor, desenha setas, põe perguntas na tela e espera o seu lance. Escreva a pergunta ou use uma das sugestões. Dá para mexer no tabuleiro enquanto ele responde.

- No alto da conversa, escolha **quem ensina**: Claude ou GPT, cada um na versão rápida ou na mais capaz. Trocar no meio não perde o fio: quem entra recebe as últimas falas.
- De fábrica, ele usa a **conta que já está aberta** no Claude Code ou no Codex deste computador. As perguntas, a posição e os dados que ele consultar, como as suas estatísticas, vão para a empresa escolhida (Anthropic ou OpenAI) e contam no limite do seu plano.
- Prefere uma **chave de API**? Clique no botão ao lado da escolha (ou em Configurações, **Professor: conta e chave**), cole e guarde. A chave é cobrada por uso, direto na conta em que foi criada. Ela fica no chaveiro do sistema, junto das outras senhas da sessão. O Seadevil não a grava em arquivo e não a mostra de novo. **Apagar a chave** volta à conta. O programa do serviço continua necessário.
- Ele só recebe as ferramentas de xadrez do Seadevil. Não lê os seus arquivos, não roda comandos e não carrega as suas configurações do Claude nem do Codex.
- Enquanto o cursor está na conversa, todas as teclas escrevem. Esc sai do campo e devolve os atalhos.
- **Apresentação da partida.** Peça "apresente esta partida inteira no tabuleiro". O professor analisa, monta um roteiro em cenas e a tela toca sozinha: os lances andam, aparecem setas, casas fortes em verde e fracas em vermelho, e variantes. Use pausar, voltar, avançar e **Ritmo**. **Perguntar** pausa e abre a conversa. Quando a cena é uma pergunta, jogue a resposta no tabuleiro: o motor confere na hora. No fim, **Guardar na partida** transforma as explicações em anotações; sem isso, nada muda na sua notação.
- **As suas estatísticas.** Peça "veja as minhas estatísticas e monte um treino". O professor lê as mesmas contas da página Estatísticas e abre na tela o quadro de que está falando, com um recado.
- **Plano de treino.** O plano dele fica no alto da página **Treino**, com o motivo de cada exercício e um botão para começar. **Tirar este plano** o apaga.
- **Suas aberturas.** Ele vê em que posição você costuma errar, o que joga ali e quanto custa, e confere o lance melhor com o motor.
- **Partida-aula.** Peça "vamos jogar uma partida, e você me ensina". Ele comenta os lances e pode deixar o motor escolher os dele, na força combinada. Se você demorar a responder, o seu lance vira uma mensagem nova na conversa e conta no limite do plano. Ele também começa partidas contra a máquina; nessas, só ajuda depois do fim.
- Todos os lances do roteiro são conferidos antes de aparecer. As explicações são da IA e podem errar; as contas são do motor.
- Dez minutos sem conversa, e o programa do professor sai da memória. A pergunta seguinte o reabre com o fio da conversa. Com a chave **Guardar as aulas dele** ligada, a conversa fica no **Diário**.
- Durante uma partida contra outra pessoa, o professor não responde.
- Sem o Claude ou o Codex no computador, o painel oferece um texto com a posição para copiar em outra IA.

**Volume das peças:** botão de alto-falante embaixo da notação. A tecla **M** liga e desliga o som. A mesma régua está em Preferências.

### Professor no terminal ou no aplicativo do Claude ou do Codex

O mesmo professor também atende de fora do programa. O Claude ou o Codex usa a conta que você já tem nele, e o que ele consulta (posições, partidas, erros e estatísticas) é enviado à empresa dele, como qualquer conversa.

Ligue uma vez só. Para o Claude:

    claude mcp add --scope user gambito -- python3 -B "/usr/share/gambito/professor.py"

Para o Codex:

    codex mcp add gambito -- python3 -B "/usr/share/gambito/professor.py"

Depois, abra o Seadevil, comece uma conversa nova no Claude ou no Codex e peça, por exemplo: "Seja meu professor de xadrez. Veja a partida que está aberta no Seadevil". Outros pedidos úteis: "que tipo de erro eu mais cometo?" e "monte um exercício com um erro meu".

- Ele não mexe no tabuleiro enquanto você faz um exercício ou joga contra o computador, e fica desligado durante partidas no Lichess.
- Quando você responde a uma pergunta, o motor confere o lance antes de o professor comentar.
- Se a tela ficar numa variante ou numa posição de aula, **Voltar à partida** leva de volta à linha principal.
- As respostas que você joga entram no estudo como variantes. O recado e as setas dele não ficam guardados.
- Ele pode errar explicações. As avaliações vêm do motor.
- Para desligar: `claude mcp remove gambito` ou `codex mcp remove gambito`.

## Motores e disputas

Também precisa do iniciador. Clique no **nome do motor**, no alto do painel à direita, ou em **Preferências**, Motores de análise.

- **Baixar**: Stockfish, Triumviratus, PlentyChess, Reckless, Coda, Hobbes, Pawnocchio, Viridithas, Stormphrax, JustBot e Lynx. O número ao lado do nome é a força na lista CCRL Blitz de dezembro de 2026. Só aparecem os que servem para o seu processador. Hobbes, Pawnocchio, Viridithas, JustBot e Lynx mostram só a melhor linha, sem alternativas. O arquivo é comparado com a impressão digital publicada, testado e só então entra na lista. Ficam em `~/.local/share/gambito/motores`.
- **Usar na análise** troca o motor das sugestões e do relatório. Contra você joga sempre o motor padrão, com a força da régua.
- **Maia** é outra coisa: uma rede treinada com partidas de pessoas, que tenta fazer o lance que um jogador daquele nível faria, inclusive os erros. São nove níveis, de 1100 a 1900, num download só (59 MB). Ela não serve para analisar. Escolha-a em **Nova partida**, em **Treinar posição** ou numa disputa entre motores. Nos primeiros lances ela varia, para as partidas não se repetirem.
- **Ajustes**, o botão com dois controles ao lado de cada motor, muda núcleos, memória, limite de força e as outras opções que o motor oferece. O Seadevil testa os valores antes de guardar. **Restaurar padrões** desfaz. Limitar a força do motor padrão também enfraquece a análise.
- **Tabelas de finais** baixa as Syzygy de três a cinco peças (984 MB). Com elas o motor sabe o resultado exato desses finais. Se o download parar no meio, baixar de novo continua de onde parou.
- **Outro motor UCI** aceita o caminho de um motor que já esteja no computador.
- **Setas no duelo**: o botão das setas, acima da notação, escolhe entre nada, só o lance, o **raciocínio** (os próximos lances que o motor espera, numerados) e as **alternativas** que ele compara. As duas primeiras formas não custam nada. As alternativas enfraquecem os dois motores: com três, o Stockfish fez 17 pontos em 60 contra ele mesmo sem elas, uns 160 pontos de rating a menos.
- **Disputa**: em **Jogar**, escolha **Máquina × máquina**, os dois motores e o número de partidas. Com duas ou mais, cada abertura é jogada duas vezes, com as cores trocadas. A partida decidida é encerrada quando os dois motores concordam por seis lances. O placar aparece acima da notação e as partidas ficam na base **Duelos entre motores**. Poucas partidas não provam qual motor é melhor.
- **Cada motor também calcula na vez do outro** (*ponder*): opção do duelo e do torneio, desligada no começo. Desligada, só calcula o motor que está na vez. Ligada, os dois calculam o tempo todo, o que dobra o trabalho do computador e pode deixá-lo lento.
- **Duas barras**: quando jogam dois motores diferentes, aparecem duas barras de avaliação. A da esquerda é do motor das brancas, a da direita é do motor das pretas. O número de cada um fica ao lado do nome. Cada motor avalia só na sua vez, então o número é o da última posição em que ele pensou. Com o mesmo motor dos dois lados, ou na análise comum, a barra é uma só: pare o ponteiro sobre ela para ver de quem é a avaliação.
- **Conversa com os motores**, no menu **Análise**: tudo o que o Seadevil pede aos motores e o que eles respondem, com hora, filtro por motor e opção de ver os cálculos. Pare o ponteiro sobre uma linha para ler o que ela quer dizer. Serve para descobrir por que um motor falhou.
- **Torneio**: em **Jogar → Torneio entre motores**, no menu do alto, ou na janela de motores. De dois a oito motores, todos contra todos ou o primeiro contra os outros.
  - O ritmo pode ser tempo por lance, relógio ou número de posições calculadas. Este último dá o resultado mais justo, porque não depende do que mais o computador estiver fazendo.
  - Cada dupla joga cada abertura duas vezes, trocando de cor. São 49 aberturas equilibradas.
  - Todos usam um núcleo e 64 MB. O torneio corre em segundo plano com prioridade baixa: você pode analisar enquanto isso, mas com relógio ou tempo por lance o resultado perde um pouco da precisão.
  - A tabela mostra pontos, confrontos diretos e a diferença de força. Diferença pequena só aparece com muitas partidas, e a tela avisa quando ainda não dá para concluir.
  - Motor que trava, fecha ou faz lance ilegal perde a partida. Depois de três falhas seguidas, o torneio para e diz qual foi.
  - Clique em uma partida para abri-la na análise, já com as avaliações. **Baixar PGN** leva todas.

## Treinar os erros das suas partidas

1. Em **Partidas**, baixe as suas partidas do Lichess.
2. Em **Treino**, clique em **Examinar partidas** e escreva quantas, das mais novas às antigas, ou peça todas. O motor procura até quatro erros por partida, sem contar posições que já estavam perdidas. Você pode continuar usando o programa. As partidas examinadas também entram no retrato do Início.
   - **Rápido** só mede a precisão, em um ou dois segundos por partida. **Normal** também confirma os erros e cria os treinos. **Profundo** faz o mesmo com mais tempo por posição, cerca de três vezes mais demorado.
   - A janela prevê o tempo e avisa quando for longo. Pode interromper: o que foi feito fica guardado, e o exame continua dali quando você pedir de novo.
3. Clique em **Treinar agora** e procure um lance melhor. Quem acerta de primeira revê a posição dias depois, com prazo cada vez maior. Quem erra ou pede a resposta a revê no dia seguinte.
4. **Não repetir** tira a posição do treino. **Ver partida** abre o jogo inteiro naquele lance.

São até dez erros novos por dia. O calendário fica dentro da base do jogador: excluir a base apaga o treino.

## Parecer completo

Em **Seu jogo**, **Parecer completo** reúne todas as partidas de um jogador, você ou outra pessoa de quem haja base, com filtros de ritmo, cor e período.

- **Precisão média**, comparada com a dos adversários das mesmas partidas, e os pontos feitos, comparados com o que o rating previa.
- **Pontos fortes e fracos**: fase da partida, peça movida, cor, abertura, pouco tempo no relógio, vantagem e defesa. Só aparece a diferença que dificilmente seria sorte. Cada ponto fraco traz exemplos, que abrem no tabuleiro, e o treino que ajuda.
- **Que erros são**: mate, peça solta, material não tomado, tática, plano ou cálculo longo.
- **Aberturas**: a chance de vitória nos lances 10 e 15. Clique em uma para abrir o raio-x dela.
- **Imprimir ou salvar em PDF** leva o parecer para fora. Ao voltar depois de novas partidas, ele conta o que mudou.

As conclusões dependem das partidas avaliadas, e a tela diz quantas são. Com menos de 30, valem pouco.

## Repertório de aberturas

Em **Treino**, **Montar repertório** lê as aberturas que você mais joga com cada cor e propõe as linhas. Seus lances passam pelo motor: se um deles custar caro, o Seadevil troca e avisa. Desmarque o que não quiser. Para pôr uma linha sua, faça os lances no tabuleiro e use **Linha do tabuleiro** ou o marcador, **Pôr a linha no repertório**.

No treino, o adversário responde sozinho e você faz os seus lances. São até dez posições novas por dia, e cada uma volta em prazos maiores conforme você acerta.

- Lance fora do repertório: o Seadevil diz se ele também é bom, se é um pouco pior ou se custa caro, e mostra a resposta. O motor só fala depois do seu lance.
- No fim da linha aparecem a avaliação da posição e o lance que mais custou, se houver. **Trocar no repertório** põe o do motor no lugar. **Jogar daqui contra a máquina** treina o meio-jogo que nasce dela.

**Raio-x da abertura.** Clique em uma abertura no parecer. A tela mostra a chance de vitória lance a lance, onde está a maior queda, quanto você pontua quando sai bem e quando sai mal, e as posições que mais custaram. Ela separa a abertura que vai mal da que vai bem e desanda depois. **Montar linhas até o lance 14** cria um treino a partir das suas partidas, com as respostas mais comuns dos seus adversários.

## Quando o lance está errado

Nos treinos dos erros, de tática, de repertório, de mate em um e em **Rever com perguntas**, qualquer lance permitido pode ser feito. O errado aparece no tabuleiro com as casas em vermelho, a peça volta sozinha em cerca de um segundo e você tenta de novo. Não é preciso esperar: clicar em outra peça já desfaz. Para a nota e para a revisão em outro dia, vale a primeira resposta. Nos finais, o lance fica e você decide se volta ou segue.

## Tática

Em **Treino**, **Baixar exercícios** traz cem mil exercícios do Lichess (22 MB, uma vez só; licença CC0). Eles vêm na sua dificuldade, que se ajusta pela primeira tentativa de cada um. Dá para escolher um tema ou treinar o seu ponto fraco. O que você errar volta em outro dia. A nota serve para escolher exercícios e não equivale ao rating do Lichess.

Repertório e resultados ficam em `~/.local/share/gambito/estudo.sqlite`, no mesmo arquivo dos estudos salvos. O botão **Cópia de segurança**, em Estudos, guarda só os estudos. Para levar também preferências, repertório, treinos e partidas, use **Arquivo → Guardar cópia completa…**.

## Corrida e coordenadas

**Corrida**, em Treino: resolva quantas táticas puder em 3 minutos, em 5 ou sem relógio. Elas começam fáceis e vão ficando difíceis. Três erros encerram. No fim aparecem as que escaparam, que voltam outro dia em **Tática para rever**. A corrida não altera a sua nota. Usa os mesmos exercícios da Tática.

**Coordenadas**: o programa pede uma casa e você clica nela, durante 30 segundos, do lado das brancas ou das pretas. Funciona sem baixar nada.

## Finais básicos

Em **Treino**, clique num dos finais. São 12 temas com 16 posições cada, de mate de dama a Lucena e Philidor. Você joga contra o motor com toda a força. Se um lance deixar escapar a vitória ou o empate, o Seadevil avisa logo depois da resposta. **Voltar lance** permite tentar outro, **Dica** mostra um bom lance e **Analisar** abre o final na análise. Conta como resolvida a posição ganha sem dica, sem aviso de erro e sem voltar lances. Seu estudo fica guardado e volta em **Encerrar**.

O aviso vem da avaliação do motor. Com as tabelas de finais instaladas ele passa a ser exato.

Em qualquer posição com até sete peças, o cilindro ao lado do nome da abertura oferece a **tabela de finais** do Lichess, com o resultado de cada lance. A posição é enviada ao site só quando você pede ou se uma fonte da internet estiver escolhida.

## Roda do mouse

Gire a roda sobre o tabuleiro: para baixo avança, para cima volta. No menu **Análise**, ou em **Preferências**, escolha o que ela percorre:

- **Lances da partida**: o que foi jogado. É o padrão.
- **Lances da máquina**: a melhor linha do motor a partir da posição aberta. É só uma demonstração: a partida não muda. Voltar tudo, clicar ou apertar **Esc** retorna à posição.
- **Desligada**.

A roda também passa os lances nos tabuleiros pequenos: Início, Diário e álbum das aberturas.

Com **Shift** apertado, a roda usa a outra opção na hora. Contra uma pessoa ou contra o computador ela nunca mostra lances do motor, e com o relógio correndo contra o computador ela não faz nada, para não estragar a partida.

**Barra de espaço**: cada aperto anda um lance na melhor linha da máquina, seja qual for a escolha da roda. **Shift + Espaço** volta um. A partida não muda.

## Lance antecipado (prémove)

Enquanto o adversário pensa, faça o seu lance: ele fica marcado em azul e sai assim que chegar a sua vez, se ainda for possível. Clicar em outro lugar, usar o botão direito ou **Esc** cancela. Vale contra o computador, no Lichess e, no crazyhouse, também para soltar peças do bolso.

Se for promoção, as quatro peças aparecem na coluna do peão. Em **Preferências** dá para promover a dama sem perguntar, só no lance antecipado ou sempre. Com **Ctrl** apertado, a pergunta volta. Ali também se desliga o lance antecipado.

## Quando a partida termina

Aparecem quatro botões: **Analisar desde o início**, **Rever com perguntas**, **Voltar ao início** e **Jogar de novo**, com as cores trocadas. No treino de uma posição, as tentativas entram no estudo como variantes e a última fica aberta.

## Aparência

Clique em **Aparência**, no pé da coluna à esquerda, ou pressione **T**. O mesmo painel fica em **Preferências**. A prévia acompanha a orientação do tabuleiro. Use **Posição inicial** para ver as 32 peças, inclusive em estudos de finais.

- Escolha uma das 12 paletas ou clique nas amostras **Claras** e **Escuras** para criar uma combinação. **Inverter** troca as cores entre as casas. **Personalizado** recupera a última combinação personalizada salva.
- Em **Vista**, escolha **Plano** ou **3D**. No 3D o tabuleiro é de madeira, e as peças são as do **Staunton**, do **Entalhe**, do **Catenária**, do **Nautilus**, da **Áurea**, do **Fibonacci**, da **Cburnett**, do **Vapor**, do **Mármore**, do **Bronze**, do **Vivo**, do **Barroco**, do **Buxo**, do **Ébano**, do **Jacarandá**, do **Brasa** ou do **Lápis**. A tecla **D** troca de vista a qualquer momento. Clicar em qualquer parte visível de uma peça vale por ela.
- O **tabuleiro 3D** se move como um modelo no FreeCAD (estilo CAD), com os mesmos gestos, a mesma velocidade e o mesmo cubo:
  - **Botão do meio** move. **Meio + esquerdo** (ou direito) gira em torno do ponto em que está o mouse, marcado por uma bolinha vermelha. **Um clique do meio** centraliza aquele ponto.
  - Com o meio apertado, **um toque rápido no esquerdo** passa para o zoom: subir aproxima, descer afasta.
  - Fora das casas, basta arrastar com o botão esquerdo ou com o direito: o tabuleiro gira em torno do próprio meio. Shift + direito também gira, e Ctrl + direito move. Dois cliques fora das casas voltam à vista de frente.
  - **Roda**: fora das casas, aproxima no ponto do mouse. Dentro delas, percorre os lances enquanto o tabuleiro está de frente. Com ele girado ou aproximado, a roda aproxima em toda parte (dá para desligar em Configurações). Ctrl + roda sempre aproxima.
  - **Cubo do canto**: clique numa **face**, numa **aresta** ou numa **quina** (vista isométrica). As quatro setas viram 45 graus, as duas curvas rodam a imagem, a bolinha mostra o lado de trás e o cubinho abre o menu com ortográfica, perspectiva e ajustar à janela.
  - Teclas: **0** isométrica, **1** frente, **2** cima, **3** direita, **4** trás, **5** baixo, **6** esquerda.
  - Em **Configurações**, desligue **Giro livre** se preferir que o tabuleiro nunca tombe, ou ligue a **Perspectiva**. A vista fica guardada.
- Quem desenha as peças em 3D é a placa de vídeo, e só quando algo muda: com o tabuleiro parado, o processador fica livre para a análise. Sem placa de vídeo, aparecem fotos das peças de madeira e o tabuleiro não gira.
- São 52 conjuntos de peças. Do Seadevil: **Seadevil**, **Imperial**, **Bauhaus**, **Gravura**, **Medalhão**, **Pixel**, **Corcel**, **Cordel**, **Nanquim**, **Marchetaria**, **Fórum**, **Forja**, **Batalha**, **Abissal**, **Staunton**, **Entalhe**, **Catenária**, **Nautilus**, **Áurea**, **Fibonacci**, **Buril**, **Vapor**, **Mármore**, **Bronze**, **Vivo**, **Barroco**, **Egito**, **Porcelana**, **Fossa**, **Sertão**, **Buxo**, **Ébano**, **Jacarandá**, **Brasa**, **Lápis**, **Regente** e **Salão**. Mármore, Bronze, Vivo e Barroco são realistas, com cavalo de verdade, e têm corpo em 3D. Egito tem faraó e hieróglifos; Porcelana é pintada de azul; Fossa são bichos do fundo do mar, em madrepérola e obsidiana; Sertão é barro pintado. Esses quatro são imagens, só para o tabuleiro plano, e no 3D aparece o Staunton. Ébano, Jacarandá, Brasa e Lápis são quatro cavalos esculpidos com o jogo inteiro no mesmo estilo: folhas de acanto em prata e ouro, madeira avermelhada com latão, laca escura com ramos de cobre, e lápis-lazúli com manto dourado. Também têm corpo em 3D, esculpido a partir das imagens. Regente, em marfim e preto, e Salão, em madeira clara e escura, são ilustrações só para o tabuleiro plano. O Buril é uma gravura antiga, feita só de linhas. O Vapor são máquinas de cobre, latão e aço, com engrenagens à vista. Catenária, Nautilus, Áurea e Fibonacci nascem de fórmulas matemáticas e têm um cavalo-marinho no lugar do cavalo. Staunton, Entalhe, Vapor e esses quatro também têm corpo em 3D. De outros autores: **Cburnett** (também em 3D, esculpida a partir do desenho original), **Merida**, **Chessnut**, **Céltico**, **Fantasia**, **Espacial**, **RhosGFX**, **Pagode**, **Kiwen-suwi**, **Totoy**, **Papel** e **Sahne**, de contornos macios, mais **AlphaDia**, **SkakNew** e **MPchess**, que vêm do TeX, o programa com que se imprimem livros de xadrez. Ajuste o tamanho entre 75% e 100% da casa e experimente com ou sem sombras.
- **Aplicar** salva a escolha. **Esc** ou o botão de fechar descarta a prévia. **Restaurar padrão** seguido de **Aplicar** volta ao tabuleiro Jade, com peças Seadevil em 91% e sombras.
- A partida permanece na mesma posição. Se a máquina estiver jogando dos dois lados ou houver relógio ativo, retome a partida pelo controle de continuação depois de fechar o painel.

Se abrir o `Gambito.html` direto, sem o programa, e em outro caminho, o navegador poderá usar um armazenamento separado. Exporte seus estudos em PGN antes de trocar de arquivo. Os quatro temas originais mantêm os mesmos identificadores da versão 0.3.

### Referências de implementação

O seletor em `src/appearance.js` guarda a escolha de tabuleiro e a de peças separadamente. Os desenhos vetoriais do Seadevil ficam em `src/pieces.js` e `src/sets.js`. Os conjuntos desenhados estão no próprio HTML; os de madeira são imagens da pasta `arte/`, que precisa acompanhar o `Gambito.html`. Sem ela, o programa volta às peças desenhadas. A prévia e o tabuleiro usam o mesmo código de desenho. Para conferir uma amostra de cada conjunto, execute `node tests/visual.cjs > amostras.svg`.

- [Lichess, seletor de tabuleiros](https://github.com/lichess-org/lila/blob/master/ui/dasher/src/board.ts) e [seletor de peças](https://github.com/lichess-org/lila/blob/master/ui/dasher/src/piece.ts) para comparar as opções visualmente.
- [Chessground, renderização](https://github.com/lichess-org/chessground/blob/master/src/render.ts) para separar o desenho das peças da lógica da posição.
- [En Croissant, preferências](https://github.com/franciscoBSalgueiro/en-croissant/blob/master/src/state/atoms.ts) para manter as escolhas visuais entre sessões.

## Deixar a máquina terminar a partida

1. Abra uma partida ou uma posição. Selecione o lance de onde quer continuar. Clique em **Máquina joga**.
2. Escolha **Por lance** ou **Por jogador**, ajuste a pausa de observação e clique em **Iniciar desta posição**. O motor calcula um novo lance por vez para o lado da vez, até mate ou empate. O botão triangular no rodapé serve apenas para reproduzir lances existentes. O cálculo usa a força máxima configurada no motor, limitada pelo tempo escolhido.
3. **Pausar máquina** ou Esc interrompe a continuação. Use **Continuar máquina** para retomar. Para assumir as peças da vez, clique em **Assumir as brancas** ou **Assumir as pretas**, acima da notação. A partida volta ao modo contra o computador no nível selecionado anteriormente.
4. Se o motor desviar da partida original, a nova sequência fica como variante. Ela aparece na notação, abaixo do lance de onde saiu. O botão do marcador salva o estudo na biblioteca. O PGN completo mantém a linha antiga como principal.

O HTML aberto diretamente usa o motor didático. Para usar Stockfish execute o iniciador abaixo e confira o nome no painel. A versão é informada pelo executável UCI. Se o Stockfish falhar durante a continuação, a partida é pausada. A sessão salva os lances, sem iniciar uma nova partida automática quando você reabre o programa.

Enquanto dois motores jogam, **Ocultar setas** desliga as setas deles sem mexer nas da análise.

## Treinar esta posição

1. No modo Análise, vá até a posição e clique em **Treinar posição**, no pé do painel.
2. Escolha **Eu de brancas**, **Eu de pretas** ou **Máquina nos dois**. A vez de jogar não muda. Se as pretas estão na vez e você escolher as brancas, a máquina faz o primeiro lance. Você pode jogar sem relógio.
3. Durante a tentativa não há setas nem avaliação. **Repetir** recomeça da mesma posição, **Trocar de lado** recomeça com a outra cor e **Outro modo** permite mudar nível e tempo. Voltar alguns lances e jogar outro começa uma nova tentativa. A anterior continua registrada. Numa tentativa cronometrada, voltar no histórico retira o relógio.
4. **Comparar e voltar** mostra a continuação original e todas as tentativas, com um tabuleiro para conferir cada lance. Marque as que quiser guardar como variantes. Sem marcar nenhuma, o estudo volta exatamente como estava.

O estudo de origem não é alterado durante o treino. Se você fechar a janela no meio, o treino reabre onde parou. As variantes guardadas entram no estudo aberto. Use o marcador para salvar em Estudos. Se o estudo terminava na posição treinada, a primeira tentativa guardada passa a ser a continuação dele. Tentativas não guardadas são descartadas ao voltar. Setas desenhadas durante a tentativa também não são levadas ao estudo.

## Como escolher o tempo

- **Por lance** limita cada busca da máquina entre 0,1 e 120 segundos. O motor pode terminar antes. Para assistir com calma, selecione uma pausa de dois ou três segundos entre o cálculo e o movimento da peça.
- **Por jogador** oferece ritmos predefinidos entre 1+0 e 90+30. Os saldos personalizados vão de 0,1 a 360 minutos e os incrementos de 0 a 300 segundos. 3+2 significa três minutos para cada lado, com acréscimo de dois segundos após cada lance. Assinale a opção de tempos diferentes para treinar com vantagem de tempo.
- **Pausa para observar o lance** vale na continuação automática. Dura de zero a dez segundos. O relógio é congelado quando a máquina responde e só volta a correr para o adversário após a peça se mover.
- Em **Nova partida**, escolha o modo contra o computador, dois jogadores locais ou **Máquina × máquina**. Em partidas humanas o tempo começa assim que o tabuleiro abre. Se quiser um jogo sem relógio, marque essa opção antes de começar.
- Use **Pausar relógio**, **Pausar máquina** ou Esc para parar. A retomada mantém os saldos. Abrir uma janela de opções pausa a partida cronometrada. A escolha da promoção faz parte do lance e consome tempo. Ao voltar no histórico para outra posição, o jogo passa à análise livre. Se quiser preservar o relógio em andamento, salve o estudo antes.
- Uma continuação nova começa com os tempos configurados na posição exibida. Para seguir com o saldo de uma continuação pausada, escolha **Continuar máquina**. O botão **Tempo** permite reconfigurar os dois relógios. Não são reconstruídos tempos antigos de um PGN importado.
- O saldo é registrado em comentários PGN, em segundos. O salvamento local da sessão guarda os saldos no último lance ou pausa. Para evitar perda de tempo ou atraso de exibição, pause antes de deixar a janela em segundo plano.
- Contra o Stockfish com relógio, só a força máxima administra o próprio tempo. No primeiro lance de uma partida 3+2 ou 5+0 ele pode pensar mais de 15 segundos. As outras respondem em até um segundo.
- Quando o tempo se esgota, a versão atual considera empate contra rei sozinho ou em posição classificada pela biblioteca como material insuficiente. Essa regra simplificada não cobre todos os casos de impossibilidade de mate.

## Para usar Stockfish no Debian

Extraia o pacote e abra um terminal na pasta Gambito. Instale o Stockfish se ainda não estiver presente e execute o iniciador.

```sh
sudo apt install stockfish
python3 gambito.py
```

A versão do pacote da distribuição pode ser mais antiga. Para escolher o [Stockfish 19 oficial](https://stockfishchess.org/download/), escolha o binário Linux compatível com a CPU e indique o caminho do executável extraído. Por exemplo, substitua o caminho abaixo pelo caminho real.

```sh
STOCKFISH="/caminho/para/stockfish-19" python3 gambito.py
```

O navegador deve abrir em http://127.0.0.1:17864/ e o painel deve exibir **Stockfish**. Mantenha o terminal aberto. Ctrl+C encerra o serviço. Sem `STOCKFISH`, o Seadevil usa o Stockfish mais novo da lista de motores. Para um binário fora do PATH e de /usr/games, use `STOCKFISH=/caminho/stockfish python3 gambito.py`. A opção `--sem-navegador` inicia apenas o serviço. A ponte usa Python 3 e a biblioteca padrão e só escuta em 127.0.0.1. O Stockfish é instalado separadamente. Se o motor não estiver disponível, o painel indica **Motor local**.

Com o programa aberto, estudos salvos, recentes, preferências e progresso ficam em `~/.local/share/gambito/estudo.sqlite`. Na primeira abertura da 0.24, o que estava no navegador passa para lá sozinho. Limpar os dados do navegador ou trocar de navegador não apaga nada disso, só o tabuleiro em andamento. O `Gambito.html` aberto diretamente, sem o programa, continua guardando tudo só no navegador, em uma biblioteca separada. Em **Estudos**, **Cópia de segurança** guarda todos num arquivo. Para restaurar, abra esse arquivo em **Importar**. O que já existe não é apagado.

Para apagar um estudo, use a lixeira no cartão dele. **Selecionar** apaga vários de uma vez, inclusive os recentes. **Desfazer** traz de volta enquanto você não sair da página Estudos.

## Velocidade da análise

- Com o Stockfish, as primeiras setas aparecem em cerca de um décimo de segundo e vão se aprofundando enquanto você olha a posição. Não é preciso esperar o fim do cálculo.
- Sem uso, os motores saem da memória: segundos depois de desligar a análise ou terminar uma partida contra a máquina; após um minuto, os motores secundários; após cinco, o principal. O próximo uso os reabre em menos de meio segundo.
- O motor usa todos os núcleos do processador menos um e 256 MB de memória para o cálculo, além da rede dele. Ao voltar a uma posição, o melhor resultado já calculado reaparece na hora.
- Em **Preferências**, o tempo por posição define até onde o cálculo se aprofunda. Aumentá-lo não atrasa as primeiras setas. **2 min** calcula por até dois minutos enquanto você permanece na posição, com mais uso do processador.

## Como estudar

- Clique na peça e no destino ou arraste. Mova as peças das duas cores no modo Análise. Na partida contra o computador as sugestões começam desligadas. Em partidas sem relógio, use o interruptor do motor para habilitar a assistência.
- Escolha de 1 a 5 variantes. A cor da avaliação corresponde à da seta, com a melhor linha em verde. Pode haver menos setas distintas se houver poucos lances legais ou promoções para o mesmo destino. Clique em uma linha para fazer o primeiro lance. O ícone de ramificação ao lado abre um segundo tabuleiro. Você pode avançar, voltar e guardar a linha inteira. **S** alterna entre alternativas e a sequência numerada da melhor linha. A quantidade de setas nessa sequência depende da extensão calculada e do número de variantes selecionado.
- A oculta ou exibe as setas. F vira o tabuleiro. Arraste com o botão direito para marcar uma ideia ou clique com ele para circular uma casa. As marcações ficam vinculadas a essa posição. Use Shift para verde, Ctrl para azul e Alt para amarelo. A cor padrão é vermelha. Repita o gesto para apagar um desenho. A **lixeira**, à esquerda dos botões de avançar, apaga todos de uma vez, também durante uma partida; se houver desenhos em outras posições, ela pergunta se é só esta ou a partida toda. O ícone de folha, à esquerda dos botões de avançar, permite guardar um comentário e classificar o lance.
- Use ←, →, Home e End para percorrer a partida. Volte e faça outro lance para criar uma ramificação. Para voltar à sequência original, clique em um lance dela na notação. O marcador ao lado do nome da abertura salva as variantes em Estudos.
- As letras brasileiras R, D, T, B e C representam rei, dama, torre, bispo e cavalo. A importação e a exportação PGN usam a notação internacional K, Q, R, B e N. O botão de importar abre um PGN por vez ou uma FEN completa. A importação e a exportação preservam variantes, comentários, símbolos NAG e marcações gráficas cal e csl nas quatro cores suportadas. A exportação inclui toda a árvore, mantendo a linha principal original. Cada partida pode ter até 300 mil caracteres, 4.000 lances no total, 800 por sequência e 40 níveis de variação. Relógios e avaliações de sites (%clk e %eval) são lidos e mantidos na exportação. As avaliações feitas aqui não são gravadas no PGN.
- **Analisar partida** avalia a linha selecionada, encerra o modo contra o computador e mostra um gráfico navegável. Valores positivos favorecem as brancas. M indica mate. As marcas ?!, ? e ?? são estimativas pela chance de vitória. A revisão rápida pode divergir de uma análise mais longa. Use o Stockfish para conferir.
- **Treino** inclui seis exercícios de mate em um. **Análise** retorna à sessão anterior.

## Desenvolvimento e testes

O código da interface fica em src. A montagem por build.py expõe operações internas de chess.js para o motor no Web Worker. O motor básico usa busca negamax, poda alfa-beta, aprofundamento iterativo e extensão de capturas. O motor básico parte da FEN atual sem o histórico de repetição. A ponte Stockfish envia a posição inicial e o histórico da linha até a posição analisada. O tabuleiro acompanha a repetição na partida. A regra de 50 lances e a repetição tripla são tratadas como empate automático.

```sh
python3 build.py
node tests/check.cjs
python3 tests/test_uci.py
python3 tests/test_regras.py
python3 -B tests/test_idiomas.py
python3 -B tests/test_clube.py
python3 -B tests/test_malhas.py
python3 -B tests/test_maquinas.py
python3 -B tests/navegador.py
bash tests/instalacao.sh
```

O número da versão é escrito só em `versao.py` e na primeira linha deste arquivo. `python3 tools/empacotar.py` monta a página e gera `pacotes/seadevil-chess_VERSÃO_all.deb`, sem senha e sem instalar. Ele se recusa a refazer um número já gerado: cada pacote entregue tem o seu. `tests/macaco.py` clica ao acaso por toda a interface e acusa qualquer erro. `tests/instalacao.sh` ensaia instalar, atualizar com a janela aberta, voltar, encerrar e remover, com `apt` de verdade, numa cópia descartável do sistema. Desenvolva com o programa instalado fechado, porque os dois usam o mesmo endereço e os mesmos dados.

O programa instalado é este mesmo código, sem compilação: `programa.py` cuida da janela, do encerramento, da atualização e da cópia dos dados.

Os testes em Node usam uma simulação mínima do DOM. O teste HTTP usa um dublê UCI. `tests/navegador.py` abre o Chrome real, sem janela e com perfil temporário, e joga contra o Stockfish instalado. Precisa de google-chrome e python3-websockets. Para testar outro motor, defina `STOCKFISH`. Para guardar capturas de tela, defina `GAMBITO_TELAS` com uma pasta existente.

`equipe.py` põe vários motores de uma linha de cálculo para revisar a partida em paralelo, `diario.py` guarda as falhas em `gambito.log`, na pasta de dados, e `copias.py` faz as cópias diárias e a completa. Na tela, `src/notas.js` dá a nota dos lances, `src/variantes.js` cuida de desfazer e do menu da notação, `src/corrida.js`, da corrida, das coordenadas e da constância, e `src/procurar.js`, da busca e da impressão. `build.py` para se dois arquivos usarem o mesmo nome no nível de fora.

`clube.py` é o servidor de convites, `amigo/` a página do convidado e `convite.py` a ligação do Seadevil com ele: veja CONVITES.md.

`torneio.py` é o árbitro dos torneios e `regras.py`, as regras do xadrez que ele usa, conferidas por `tests/test_regras.py`. As aberturas ficam em `vendor/livro.json`, geradas por `python3 tools/livro.py`. Os torneios ficam em `torneios.sqlite`, na pasta de dados.

`motores.py` cuida do catálogo e dos ajustes, e `tabelas.py` das Syzygy. As posições de finais ficam em `vendor/finais.json`, geradas por `python3 tools/finais.py`, que confere cada uma na tabela do Lichess.

`sites.py` baixa as partidas de um jogador aos lotes, `casa.py` tem as regras do crazyhouse do lado do Python, `src/premove.js` cuida do lance antecipado e da escolha da promoção, `src/roda.js`, da roda do mouse e da barra de espaço, `src/grafico.js`, do gráfico, e `src/partida.js`, dos comandos contra a máquina. As aberturas do torneio de crazyhouse ficam em `vendor/livro-crazyhouse.json`, geradas por `tools/livro.py crazyhouse`.

`aula.py` abre o Claude ou o Codex e cuida da conversa com o professor, `chaves.py` guarda as chaves de API no chaveiro do sistema, `professor.py` dá a ele as ferramentas de xadrez e `src/paineis.js` desenha os dois painéis da coluna. `uci.py` guarda as últimas 6.000 falas dos motores. `vendor/pecas.json` é gerado por `tools/pecas.py` a partir dos SVG.

`estatisticas.py` faz as contas da página Estatísticas, `retrato.py` as entrega ao professor, `encontros.py` escolhe a posição do Início e `anotacoes.py` guarda o diário. Na tela, são `src/estatisticas.js`, `src/encontro.js`, `src/caderneta.js`, `src/linhas.js` (tabuleiro das aberturas) e `src/escola.js` (plano de treino e partida-aula).

`maquinas.py` lê as páginas dos sites de testes de motores e importa as partidas; `parecer.py` monta o parecer e o raio-x das aberturas. `bases.py` importa PGN para SQLite e responde às consultas. `lichess.py` cuida da conta e das fontes da internet. Os dois usam só a biblioteca padrão do Python. Arquivos .zst precisam do programa `zstd`. O cenário `partidas` usa uma imitação local do Lichess.

A versão em inglês é montada junto: `idioma.py` troca os textos da página pelos de `idiomas/en.json`, e `build.py` grava `Gambito.html` e `Gambito.en.html`. A montagem para se sobrar uma tradução sem uso. Os avisos do servidor são traduzidos na saída, por `idiomas/servidor.en.json`; os dados guardados ficam sempre em português, e por isso servem aos dois idiomas. Texto novo na tela pede uma linha nova nesses arquivos: `tests/test_idiomas.py` acusa o que faltar.

Os nomes das aberturas ficam em `vendor/aberturas.json` e `vendor/aberturas.en.json`, gerados por `node tools/aberturas.cjs pasta` a partir dos arquivos a.tsv a e.tsv do projeto de origem. Os lances de cada posição ficam em `vendor/aberturas-lances.json`, conferidos um a um por `node tools/linhas-aberturas.cjs`. `versoes/` guarda cópias de versões anteriores.

## Créditos e licenças

O Seadevil Chess é software livre, sob a [GPL versão 3 ou posterior](../LICENSE). Autores e licenças de tudo o que vem de fora estão em [TERCEIROS.md](TERCEIROS.md).
