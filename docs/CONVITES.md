# Convites: jogar com um amigo por um link

Quem convida usa o Seadevil. O amigo abre o link e joga pelo navegador, no celular ou no computador, sem conta e sem instalar nada.

## Ensaiar sem internet, só neste computador
Com o servidor da internet configurado, os convites saem por ele. Para ensaiar em casa, apague o endereço em **Servidor de convites**.

1. No Seadevil, **Jogar › Convidar um amigo**. Escreva seu nome e clique em **Criar convite**.
2. Copie o link e abra em outra janela do navegador. Ali você é o amigo.
3. Jogue os dois lados. Nada sai do computador.

## O que o servidor faz
- Confere cada lance, guarda o relógio e decide mate, afogamento, repetição, 50 lances, falta de peças e tempo esgotado.
- Se a internet de alguém cair, a partida espera por essa pessoa, com o relógio correndo. Depois de 60 segundos fora, e na vez de quem sumiu, o outro pode reivindicar a vitória.
- Se o próprio servidor reiniciar, a partida volta do mesmo ponto e ninguém perde tempo.
- O link vale para uma pessoa, a primeira que entrar, e vence em 24 horas. Também cai se o Seadevil de quem convidou ficar 10 minutos fechado.
- As partidas são apagadas do servidor 24 horas depois do fim. A sua cópia fica no Seadevil.
- Só convida quem tem a chave. O servidor guarda apenas uma impressão dela, que não serve para entrar.

Durante a partida, a análise do Seadevil fica travada. O programa não tem como impedir que alguém use outro programa ao lado.

## Correspondência
- O pedido leva `days` (1 a 14 dias por lance) e `assist` (motor permitido ou não). O prazo recomeça a cada lance e, vencido, o servidor encerra por tempo.
- Sem conta: cada lado tem uma senha própria da partida. A do amigo vai no link de volta (`#código.senha`), que abre em outro aparelho. Quem perder esse link não consegue voltar.
- O Seadevil guarda a lista em `cartas.json`, na pasta de dados, só para o dono do computador, e pergunta ao servidor a cada 40 segundos enquanto está aberto (`correio.py`).
- Partida por correspondência não cai pela ausência de ninguém, só pelo prazo.

## Ritmos ao vivo
Só há xadrez comum, de 3+2 a 30+0. O atraso da internet sai do relógio de quem joga: em ritmos lentos não se nota.

## Montar o seu servidor

O Seadevil não traz nenhum servidor configurado. Quem quiser jogar pela internet monta o próprio, em qualquer Linux com Python 3.11 ou mais novo: são poucos arquivos, sem banco de dados e sem dependências.

1. `python3 tools/pacote_convites.py` gera o pacote. Extrair em `/opt` e copiar `seadevil-convites.service` para `/etc/systemd/system/`. Precisa de Python 3.11 ou mais novo.
2. Criar a chave, que aparece uma única vez na tela:
   `sudo systemd-run --pty -p DynamicUser=yes -p User=seadevil-convites -p StateDirectory=seadevil-convites -E SEADEVIL_CONVITES=/var/lib/seadevil-convites python3 -B /opt/seadevil-convites/clube.py chave`
3. `sudo systemctl enable --now seadevil-convites`.
4. Ponha na frente um servidor com HTTPS: Cloudflare Tunnel, Caddy ou nginx. A porta 8017 fica só interna.
5. No Seadevil, em **Convidar um amigo › Servidor de convites**, colar o endereço e a chave.

Com Caddy: `endereço { reverse_proxy 127.0.0.1:8017 }`. Com nginx, o `location /` precisa de `proxy_pass http://127.0.0.1:8017; proxy_buffering off; proxy_read_timeout 60s; proxy_set_header X-Forwarded-For $remote_addr;`.

O `--proxy` só pode ser usado com um servidor na frente que escreva o `X-Forwarded-For`: é por ele que se freia quem tenta adivinhar convites.

### Cuidar dele
- **Atualizar:** guarde uma cópia do programa e de `/var/lib/private/seadevil-convites`, extraia o pacote novo por cima e reinicie o serviço. As partidas em andamento voltam do mesmo ponto.
- **Testar:** `python3 -B tests/internet.py`, `python3 -B tests/internet_telas.py https://ENDEREÇO` e `python3 -B tests/internet_cartas.py https://ENDEREÇO`.

## Para quem for mexer no código
- `clube.py`: o servidor. `amigo/`: a página do amigo, que `build.py` junta em `amigo.html`. `convite.py`: endereço, chave e ensaio. `jogar.py`: a partida, igual à do Lichess. `src/convite.js`: as janelas.
- A conversa segue um pedaço da API de tabuleiro do Lichess (`/api/board/game/...`), com acréscimos nossos: `/api/invite/CÓDIGO`, `/api/invite/CÓDIGO/join`, `rematch/yes`, `rematch/no` e os campos `youAre`, `rematch` e `color`.
- Testes: `python3 -B tests/test_clube.py`, `python3 -B tests/navegador.py amigo amigo_queda`.
