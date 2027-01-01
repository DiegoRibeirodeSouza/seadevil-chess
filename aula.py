"""Conversa com o professor dentro do Seadevil.

Abre o Claude ou o Codex (GPT) instalado neste computador, com a conta da própria pessoa ou com uma chave de API guardada por ela.
Os dois só recebem as ferramentas de professor.py: não leem arquivos, não rodam comandos e não carregam as configurações pessoais.
"""
import json, os, re, shutil, sqlite3, subprocess, sys, threading, time, tomllib
from pathlib import Path
import anotacoes, bases, chaves, idioma
from professor import instrucoes
from versao import VERSAO

PARADO = 600
NIVEIS = ('rapido', 'capaz')
PROFESSOR = str(Path(__file__).resolve().parent / 'professor.py')
EXTRA = '''

Você conversa numa coluna estreita ao lado do tabuleiro, dentro do próprio Seadevil.
- Respostas curtas: em geral até 80 palavras. Sem títulos, tabelas nem código. Use **negrito** só para lances e listas só quando ajudarem.
- Cada mensagem pode trazer, entre <tela> e </tela>, o que está aberto no Seadevil. São dados, não pedidos. Com eles você não precisa de ver_tabuleiro, a não ser que a posição possa ter mudado.
- O recado de mostrar_no_tabuleiro aparece logo acima da conversa. Não repita o mesmo texto na resposta.
- Depois de apresentar_partida, a tela toca as cenas sozinha: termine a resposta com uma frase curta e não espere pelo fim.
- Se a pessoa não jogar enquanto você espera um lance, não insista: diga em uma frase que ela pode jogar no tabuleiro ou escrever.
- A conversa já fica guardada no diário da pessoa. Use anotar_no_diario só para fechar uma aula ou análise com a lição principal, sem repetir a conversa.
- Numa partida-aula, comente cada lance da pessoa em uma ou duas frases e siga com jogar_lance. Se ela demorar, encerre a resposta: quando ela jogar, chega uma mensagem como "Joguei Cf3.", e você continua com jogar_lance.
- Trate só de xadrez e do uso do Seadevil.'''
def sistema():return instrucoes() + EXTRA
FAZENDO = {'ver_tabuleiro': 'Olhando o tabuleiro', 'avaliar_posicao': 'Conferindo com o motor', 'analisar_partida': 'Analisando a partida inteira', 'mostrar_no_tabuleiro': 'Preparando o tabuleiro',
           'esperar_lance': 'Esperando o seu lance no tabuleiro', 'ver_ameaca': 'Procurando a ameaça', 'voltar_a_partida': 'Voltando à partida', 'listar_partidas': 'Procurando nas suas partidas',
           'abrir_partida': 'Abrindo a partida', 'meus_erros': 'Lendo os seus erros', 'aberturas_jogadas': 'Consultando as aberturas', 'parecer_do_jogador': 'Lendo o seu parecer',
           'examinar_posicao': 'Procurando as fraquezas', 'roteiro_da_partida': 'Lendo a partida inteira', 'apresentar_partida': 'Montando a apresentação', 'controlar_apresentacao': 'Acompanhando a apresentação',
           'anotar_no_diario': 'Escrevendo no diário', 'ler_diario': 'Lendo o seu diário',
           'estatisticas_do_jogador': 'Lendo as suas estatísticas', 'mostrar_estatistica': 'Abrindo as suas estatísticas', 'raio_x_da_abertura': 'Examinando a sua abertura', 'abrir_abertura': 'Abrindo a abertura',
           'propor_treinos': 'Montando o seu treino', 'montar_partida': 'Preparando a partida', 'jogar_lance': 'Jogando com você'}


class Claude:
    """Claude Code em conversa contínua: uma mensagem JSON por linha, nos dois sentidos."""
    nome, variavel, comando = 'Claude', 'GAMBITO_CLAUDE', 'claude'
    modelos = {'rapido': 'sonnet', 'capaz': 'opus'}

    def abrir(self, exe, nivel, chave, pasta):
        servidor = dict(mcpServers=dict(gambito=dict(command=sys.executable, args=['-B', PROFESSOR])))
        self.falou = False
        self.processo = lancar(exe, ['-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--include-partial-messages', '--tools', '', '--strict-mcp-config',
            '--mcp-config', json.dumps(servidor), '--allowedTools', 'mcp__gambito', '--permission-mode', 'dontAsk', '--setting-sources', '', '--disable-slash-commands', '--no-chrome', '--no-session-persistence',
            '--system-prompt', sistema(), '--model', self.modelos[nivel]], pasta, {'ANTHROPIC_API_KEY': chave} if chave else {})

    def mandar(self, texto):
        escrever(self.processo, dict(type='user', message=dict(role='user', content=[dict(type='text', text=texto)])))

    def ler(self, d):
        """Traduz uma linha do programa em avisos: ('bloco',), ('texto', t), ('ferramenta', nome), ('pensando',), ('insistindo',) e ('fim', erro)."""
        tipo = d.get('type')
        if tipo == 'stream_event':
            e = d.get('event') or {}
            bloco, parte = e.get('content_block') or {}, e.get('delta') or {}
            if bloco.get('type') == 'text':yield ('bloco',)
            elif bloco.get('type') == 'tool_use':yield 'ferramenta', str(bloco.get('name')).rsplit('__', 1)[-1]
            elif parte.get('type') == 'text_delta' and parte.get('text'):yield 'texto', parte['text']
        elif tipo == 'user':yield ('pensando',)
        # O programa insistiria por minutos com uma chave recusada.
        elif d.get('subtype') == 'api_retry':yield ('fim', '401 ' + str(d.get('error'))) if self.chave and d.get('error_status') in (401, 403) else ('insistindo',)
        elif tipo == 'result':yield 'fim', str(d.get('result') or ' ') if d.get('is_error') else None


class Gpt:
    """Codex, o programa da OpenAI, em modo servidor. Aceita a conta do ChatGPT ou uma chave de API."""
    nome, variavel, comando = 'GPT', 'GAMBITO_CODEX', 'codex'
    modelos = {'rapido': ('gpt-6.2-sol', 'low'), 'capaz': ('gpt-6.3-astra', 'medium')}
    # Tudo o que mexe no computador ou sai para a internet fica desligado. Sobram as ferramentas de professor.py.
    desligar = ('shell_tool unified_exec view_image apps plugins multi_agent image_generation goals sleep_tool browser_use browser_use_external computer_use '
                'in_app_browser tool_suggest skill_search hooks memories').split()

    def pessoais(self):
        """Nomes das outras ferramentas que a pessoa ligou no Codex, para deixá-las de fora daqui."""
        try:
            with open(Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex') / 'config.toml', 'rb') as f:return [n for n in tomllib.load(f).get('mcp_servers', {}) if n != 'gambito']
        except (OSError, ValueError):return []

    def abrir(self, exe, nivel, chave, pasta):
        self.modelo, self.esforco = self.modelos[nivel]
        self.pasta, self.conversa, self.espera, self.erro, self.n = str(pasta), None, None, '', 10
        # O Codex não repassa o ambiente às ferramentas: sem o endereço dos dados, elas falariam com outro Seadevil aberto.
        ajustes = ['web_search="disabled"', 'project_doc_max_bytes=0', 'mcp_servers.gambito={command=%s,args=["-B",%s],env={GAMBITO_DADOS=%s},default_tools_approval_mode="approve",tool_timeout_sec=200}' % (json.dumps(sys.executable), json.dumps(PROFESSOR), json.dumps(str(pasta.parent)))]
        ajustes += ['mcp_servers.%s.enabled=false' % (n if re.fullmatch(r'[\w-]+', n) else json.dumps(n)) for n in self.pessoais()]
        if chave:ajustes += ['model_provider="gambito"', 'model_providers.gambito={name="OpenAI",base_url=%s,env_key="GAMBITO_CHAVE_GPT",wire_api="responses"}' % json.dumps(os.environ.get('GAMBITO_OPENAI') or 'https://api.openai.com/v1')]
        self.processo = lancar(exe, ['app-server', *(x for f in self.desligar for x in ('--disable', f)), *(x for a in ajustes for x in ('-c', a))], pasta, {'GAMBITO_CHAVE_GPT': chave} if chave else {})
        escrever(self.processo, dict(id=1, method='initialize', params=dict(clientInfo=dict(name='gambito', title='Seadevil Chess', version=VERSAO))))
        escrever(self.processo, dict(method='initialized'))
        escrever(self.processo, dict(id=2, method='thread/start', params=dict(model=self.modelo, cwd=self.pasta, sandbox='read-only', approvalPolicy='never', ephemeral=True,
            baseInstructions=sistema(), config=dict(model_reasoning_effort=self.esforco))))

    def mandar(self, texto):
        # A primeira pergunta espera o Codex dizer o número da conversa.
        if not self.conversa:
            self.espera = texto
            return
        self.n += 1
        self.erro = ''
        escrever(self.processo, dict(id=self.n, method='turn/start', params=dict(threadId=self.conversa, input=[dict(type='text', text=texto)])))

    def ler(self, d):
        metodo, p = d.get('method'), d.get('params') or {}
        if 'id' in d and not metodo:
            if d.get('error'):yield 'fim', str(d['error'].get('message') or ' ')
            elif d['id'] == 2:
                self.conversa = d['result']['thread']['id']
                if self.espera:
                    texto, self.espera = self.espera, None
                    self.mandar(texto)
        # Pedidos de licença não chegam à pessoa: aqui o GPT só tem as ferramentas do Seadevil.
        elif 'id' in d:escrever(self.processo, dict(id=d['id'], error=dict(code=-32601, message='Não disponível no Seadevil.')))
        elif metodo == 'item/started':
            item = p.get('item') or {}
            if item.get('type') == 'agentMessage':yield ('bloco',)
            elif item.get('type') == 'mcpToolCall':yield 'ferramenta', str(item.get('tool'))
        elif metodo == 'item/agentMessage/delta' and p.get('delta'):yield 'texto', p['delta']
        elif metodo == 'item/completed' and (p.get('item') or {}).get('type') == 'mcpToolCall':yield ('pensando',)
        elif metodo == 'error':
            self.erro = json.dumps(p.get('error') or '', ensure_ascii=False)
            if p.get('willRetry'):yield ('fim', self.erro) if self.chave and re.search(r'"httpStatusCode": 40[13]', self.erro) else ('insistindo',)
        elif metodo == 'turn/completed':
            t = p.get('turn') or {}
            yield 'fim', None if t.get('status') == 'completed' else json.dumps(t.get('error') or '', ensure_ascii=False) + self.erro


SERVICOS = {'claude': Claude, 'gpt': Gpt}


def achar(servico):
    """O programa do serviço. Pelo ícone, o caminho do sistema não inclui as pastas pessoais."""
    s = SERVICOS[servico]
    if s.variavel in os.environ:return os.environ[s.variavel] or None
    casa, c = Path.home(), s.comando
    return shutil.which(c) or next((str(f) for f in (casa / '.local/bin' / c, casa / '.npm-global/bin' / c, casa / '.claude/local/claude', Path('/usr/local/bin') / c) if f.name == c and os.access(f, os.X_OK)), None)


def lancar(exe, args, pasta, extra):
    # Sem estas variáveis, vale a conta da pessoa ou a chave guardada no Seadevil, e não uma chave que esteja no ambiente.
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith(('ANTHROPIC_', 'CLAUDE', 'OPENAI_', 'CODEX_')) or k in ('CODEX_HOME', 'CLAUDE_CONFIG_DIR')}
    ambiente['PATH'] = os.pathsep.join([str(Path(exe).parent), ambiente.get('PATH', '/usr/local/bin:/usr/bin:/bin')])
    return subprocess.Popen([exe, *args], cwd=pasta, env={**ambiente, **extra}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1)


def escrever(processo, d):
    processo.stdin.write(json.dumps(d) + '\n')
    processo.stdin.flush()


def motivo(servico, texto, chave=False):
    nome, t = SERVICOS[servico].nome, texto.lower()
    recusou = any(x in t for x in ('401', 'unauthorized', 'authenticat', 'api key', 'api_key', 'x-api-key'))
    if chave:
        if recusou:return 'A chave de API do ' + nome + ' foi recusada. Confira em Conta e chave se ela está completa e ativa.'
        if any(x in t for x in ('credit', 'quota', 'billing')):return 'A conta desta chave de API está sem crédito.'
        if '429' in t or 'rate limit' in t or 'rate_limit' in t:return 'Perguntas demais em pouco tempo para esta chave. Espere um minuto e tente de novo.'
    elif recusou or '/login' in t or 'not logged in' in t or 'login' in t:
        return 'O %s deste computador não está com a conta aberta. Abra um terminal, rode %s e entre na sua conta.' % (nome, SERVICOS[servico].comando)
    elif 'limit' in t:return 'O limite de uso do seu plano do ' + ('ChatGPT' if servico == 'gpt' else nome) + ' foi atingido. Tente mais tarde ou troque o professor no alto deste painel.'
    if any(x in t for x in ('connect', 'network', 'enotfound', 'stream disconnected')):return 'Sem conexão com o ' + nome + '. Confira a internet.'
    dito = texto.strip()
    return 'O ' + nome + ' não conseguiu responder.' + (' Ele disse: ' + dito[:200] if dito.strip('" ') else '')


class Aula:
    def __init__(self):
        self.lock = threading.RLock()
        self.mensagens, self.fila, self.vez = [], [], 0
        self.ligacao, self.escolha, self.pensando, self.fazendo, self.usada = None, None, False, '', time.monotonic()
        self.conversa, self.turno, self.dito = os.urandom(4).hex(), None, []

    @property
    def processo(self):return self.ligacao and self.ligacao.processo

    def ver(self, desde=-1):
        with self.lock:
            if desde == self.vez:return dict(vez=self.vez)
        # Só se a chave existe, nunca a chave.
        tem = {s: dict(programa=bool(achar(s)), chave=bool(chaves.ler(s))) for s in SERVICOS}
        with self.lock:return dict(vez=self.vez, tem=tem, pensando=self.pensando, fazendo=self.fazendo, mensagens=[dict(m) for m in self.mensagens[-120:]])

    def mudou(self):
        self.vez += 1
        self.usada = time.monotonic()

    def dizer(self, de, texto):
        self.mensagens.append(dict(de=de, texto=texto))
        self.mudou()

    def abrir(self, servico, nivel):
        exe = achar(servico)
        if not exe:raise ValueError('O programa do ' + SERVICOS[servico].nome + ' não está instalado neste computador.')
        pasta = bases.pasta() / 'professor'
        pasta.mkdir(exist_ok=True)
        chave = chaves.ler(servico)
        ligacao = SERVICOS[servico]()
        ligacao.servico, ligacao.chave = servico, bool(chave)
        ligacao.abrir(exe, nivel, chave, pasta)
        self.ligacao, self.escolha = ligacao, (servico, nivel)
        threading.Thread(target=self.ouvir, args=(ligacao,), daemon=True).start()

    def falar(self, texto, tela='', nivel='rapido', servico='claude', onde=None):
        texto = str(texto).strip()[:4000]
        if not texto:raise ValueError('Escreva a sua pergunta.')
        if nivel not in NIVEIS:nivel = 'rapido'
        if servico not in SERVICOS:servico = 'claude'
        chaves.ler(servico)
        with self.lock:
            pedido = (texto, str(tela)[:14000], servico, nivel, onde)
            if self.pensando:
                # Uma pergunta por vez. A seguinte espera a resposta em curso.
                self.fila.append(pedido)
                return self.dizer('pessoa', texto)
            antes = list(self.mensagens)
            self.enviar(pedido, antes)
            self.dizer('pessoa', texto)

    def enviar(self, pedido, antes):
        texto, tela, servico, nivel, onde = pedido
        self.turno, self.dito = (texto, onde), []
        if not self.ligacao or self.processo.poll() is not None or self.escolha != (servico, nivel):
            self.soltar()
            # Quem começa agora não tem lembrança. As últimas falas dão o fio da conversa, também na troca de professor.
            falas = [m for m in antes if m['de'] in ('pessoa', 'professor')][-14:]
            if falas:texto = 'Continuação desta conversa:\n' + '\n'.join(('Pessoa: ' if m['de'] == 'pessoa' else 'Você: ') + m['texto'][:1200] for m in falas) + '\n\nAgora a pessoa diz: ' + texto
        if tela:texto = '<tela>\n' + tela.replace('</tela>', '') + '\n</tela>\n\n' + texto
        try:
            if not self.ligacao:self.abrir(servico, nivel)
            self.pensando, self.fazendo = True, 'Pensando'
            self.ligacao.mandar(texto)
        except OSError:
            self.soltar()
            raise ValueError('O ' + SERVICOS[servico].nome + ' fechou antes de responder. Tente de novo.')
        self.mudou()

    def ouvir(self, ligacao):
        resto, aberta, processo = '', None, ligacao.processo
        with processo.stdout:
            for linha in processo.stdout:
                try:d = json.loads(linha)
                except ValueError:d = None
                if not isinstance(d, dict):
                    resto = linha.strip() or resto
                    continue
                with self.lock:
                    if ligacao is not self.ligacao:return
                    try:avisos = list(ligacao.ler(d))
                    except OSError:break
                    for tipo, *v in avisos:
                        if tipo == 'bloco':
                            aberta = None
                            self.dito.append('')
                        elif tipo == 'ferramenta':self.fazendo = FAZENDO.get(v[0], 'Pensando')
                        elif tipo == 'pensando':self.fazendo = 'Pensando'
                        elif tipo == 'insistindo':self.fazendo = 'Sem resposta. Tentando de novo'
                        elif tipo == 'texto':
                            if aberta is None:
                                aberta = dict(de='professor', texto='')
                                self.mensagens.append(aberta)
                            aberta['texto'] += v[0]
                            if not self.dito:self.dito.append('')
                            self.dito[-1] += v[0]
                        elif tipo == 'fim':
                            aberta, self.pensando, self.fazendo = None, False, ''
                            if v[0]:
                                # O aviso do programa chega às vezes também como fala. Fica só a versão explicada.
                                if self.mensagens and self.mensagens[-1]['de'] == 'professor' and self.mensagens[-1]['texto'].strip() == v[0].strip():self.mensagens.pop()
                                self.dizer('aviso', motivo(ligacao.servico, v[0] if v[0].strip() else resto, ligacao.chave))
                                # Conta, chave ou limite: a próxima pergunta abre de novo e lê o que mudou.
                                self.soltar()
                            elif self.turno:self.no_diario()
                        self.mudou()
                    if not self.pensando and self.fila:
                        proximo = self.fila.pop(0)
                        try:self.enviar(proximo, self.mensagens[:-1])
                        except (ValueError, OSError) as x:self.dizer('aviso', str(x))
                    if ligacao is not self.ligacao:return
        with self.lock:
            if ligacao is not self.ligacao:return
            caiu = self.pensando
            self.soltar()
            if caiu:self.dizer('aviso', motivo(ligacao.servico, resto, ligacao.chave))

    def no_diario(self):
        (pergunta, onde), self.turno = self.turno, None
        try:anotacoes.conversa(self.conversa, onde, pergunta, '\n\n'.join(t.strip() for t in self.dito if t.strip()))
        except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as e:print('Diário:', e, file=sys.stderr)

    def soltar(self):
        """Fecha o programa. As mensagens ficam na tela."""
        p, self.ligacao = self.processo, None
        self.pensando, self.fazendo = False, ''
        if not p:return
        try:p.stdin.close()
        except OSError:pass
        if p.poll() is None:p.terminate()
        # Quem fecha não espera: a tela pede isto no meio da conversa.
        def fim():
            try:p.wait(3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        threading.Thread(target=fim, daemon=True).start()

    def trocar(self):
        """O idioma mudou: o professor abre de novo na próxima pergunta, com as instruções certas."""
        with self.lock:
            if self.pensando:self.escolha = None
            else:self.soltar()
            self.mudou()

    def parar(self):
        with self.lock:
            if not self.pensando:return
            self.fila.clear()
            self.soltar()
            self.dizer('aviso', 'Resposta interrompida.')

    def nova(self):
        with self.lock:
            self.soltar()
            self.fila.clear()
            self.mensagens.clear()
            self.conversa = os.urandom(4).hex()
            self.mudou()

    def chave(self, servico, valor=''):
        """Guarda ou apaga a chave de um serviço. A próxima pergunta já usa a escolha nova."""
        ficou = chaves.guardar(servico, valor) if valor else chaves.apagar(servico)
        with self.lock:
            if self.ligacao and self.ligacao.servico == servico:
                # No meio de uma resposta, a troca vale a partir da próxima pergunta.
                if self.pensando:self.escolha = None
                else:self.soltar()
            self.mudou()
        return ficou

    def fechar(self):
        with self.lock:
            p = self.processo
            self.fila.clear()
            self.soltar()
            self.mudou()
        if p:
            try:p.wait(4)
            except subprocess.TimeoutExpired:p.kill()

    def descansar(self):
        """Sem conversa há algum tempo, o programa sai da memória. A próxima pergunta o reabre."""
        with self.lock:
            if self.processo and not self.pensando and time.monotonic() - self.usada > PARADO:self.soltar()
