#!/usr/bin/env python3
"""A versão em inglês está completa, e a em português continua intacta. Uso: python3 -B tests/test_idiomas.py"""
import ast, json, os, re, sys, tempfile, unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.environ['GAMBITO_DADOS'] = tempfile.mkdtemp(prefix='gambito-idioma-')
import idioma

PORTUGUES = re.compile(r'[ãõçáéíóúâêôàÃÕÇÁÉÍÓÚÂÊÔÀ]|\b(?:de|da|do|das|dos|para|com|uma|um|que|seu|sua|lances?|partidas?|motor(?:es)?|jogo|jogar|brancas|pretas|dama|torre|bispo|cavalo|sem|foi|por|em|erros?|empates?|abrir|fechar|baixar|salvar|guardar|treinos?|finais|dias|horas|mais|melhor|voltar|linhas?|vazio|nada)\b', re.I)
# Nomes próprios das peças, partes de código e o que a página já mostra nos dois idiomas.
FICAM = {'Ébano', 'Jacarandá', 'Lápis', 'Brasa', 'Salão', 'é', 'Áurea', 'Sertão', 'Catenária', 'Mármore', 'Fórum', 'Céltico', 'Medalhão', 'ó', 'á', 'ã', 'Divirta-se!', 'Você também!', 'Agradeço!', 'Olá!', 'Português', 'Português (Brasil)', '/caminho/do/motor', '/guardar', 'o que'}
# O registro de Diagnóstico, os textos para o terminal e a página do amigo, que já é bilíngue.
FORA = {'build.py', 'idioma.py', 'clube.py', 'professor.py', 'diario.py'}
TERMINAL = ('Falha ao soltar motor', 'Falha na base:', 'Não foi possível ler os estudos', 'Falha nas bases', 'Falha no motor', 'O endereço http', '| Ctrl+C', 'Não foi possível copiar os dados', 'a base dos estudos está',
            'Não foi possível fazer a cópia do dia', 'Correspondência:', 'Leitura da conversa', 'Conversa da partida', '(estudo pessoal', 'Pedido cancelado', 'Busca cancelada', 'O motor excedeu', 'Motor encerrado',
            'Página fechada', 'Aba fechada', 'Seadevil Chess: chave do', 'o motor fechou', 'Diário:')


class Idiomas(unittest.TestCase):
    maxDiff = None
    @classmethod
    def setUpClass(c):
        c.textos = json.loads((RAIZ / 'idiomas/en.json').read_text())
        c.fontes = {f.name: f.read_text() for f in sorted((RAIZ / 'src').glob('*.js'))}

    def test_portugues_intacto(self):
        vazia = idioma.Tabela({})
        for nome, js in self.fontes.items():self.assertEqual(vazia.codigo(nome, js), js, nome)

    def test_nada_esquecido_na_tela(self):
        t = idioma.Tabela(self.textos)
        for nome, js in self.fontes.items():t.codigo(nome, js)
        t.texto('index.html', (RAIZ / 'src/index.html').read_text())
        # Palavra solta em minúscula é código; as que aparecem na tela têm chave com o arquivo.
        sobras = {k: sorted(v) for k, v in t.faltam.items() if PORTUGUES.search(k) and k not in FICAM and not idioma.CODIGO.fullmatch(k) and not re.search(r'[{}=]|\w\.\w', k)}
        self.assertEqual(sobras, {})
        self.assertEqual(set(self.textos) - t.usados, set())
        # Uma palavra colada num espaço quase sempre aparece na tela. Estas são classes, estilos e comandos.
        codigo = set('wait dark dot recent selected take wrong solid disabled checked hidden mine open min none branc pret odd as rating attempt info left top height width z-index px mine wide noted risk'.split())
        soltas = [(nome, c) for nome, js in self.fontes.items() for c in (idioma.cru(x[3]) for x in idioma.pedacos(js)) if re.fullmatch(r' [a-zà-ú-]{2,} ?|[a-zà-ú-]{2,} ', c) and t.texto(nome, c) == c and c.strip() not in codigo]
        self.assertEqual(soltas, [])

    def test_nada_esquecido_no_servidor(self):
        d = json.loads((RAIZ / 'idiomas/servidor.en.json').read_text())
        igual = lambda s: re.sub(r'%(?:\.\d)?[sdf]', '%s', s)
        chaves = '\n'.join(map(igual, [*d['frases'], *d['partes']]))
        faltam = []
        for f in sorted(RAIZ.glob('*.py')):
            if f.name in FORA:continue
            arvore, notas = ast.parse(f.read_text()), set()
            de_fora = {id(k) for x in ast.walk(arvore) if isinstance(x, ast.Dict) for k in x.keys}
            for x in ast.walk(arvore):
                if isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant):notas.add(id(x.value))
            for x in ast.walk(arvore):
                if not isinstance(x, ast.Constant) or not isinstance(x.value, str) or id(x) in notas:continue
                s = x.value.strip()
                if re.search(r'SELECT|INSERT|CREATE|UPDATE|DELETE|[<>]|\\n\\n', s) or not (re.search('[ãõçáéíóúâêô]', s) or re.match(r'[A-Z][a-z]+ [a-z]+ [a-z]', s)):continue
                if s.startswith(TERMINAL) or f.name == 'aula.py' and len(s) > 300 or re.match('Continuação desta|Agora a pessoa|Você: ', s):continue
                # As duas frases montadas com plural têm as próprias linhas na lista. As chaves em inglês vêm dos servidores.
                if re.match(r'%d já existia|Há mais %d|No such user|Not your|Invalid time control|This game cannot', s) or id(x) in de_fora or s == 'Você:' or s == 'dão mate':continue
                if igual(s) not in chaves and idioma.ingles(s) == s:faltam.append((f.name, x.lineno, s[:90]))
        self.assertEqual(faltam, [])

    def test_modelos(self):
        d = json.loads((RAIZ / 'idiomas/servidor.en.json').read_text())
        for grupo in d.values():
            for k, v in grupo.items():self.assertEqual(k.count('%s'), v.count('%s'), k)
        # Nenhum lance em notação portuguesa sobrou nas traduções.
        for v in self.textos.values():self.assertIsNone(re.search(r'\b[DTC]x?[a-h][1-8]\b', v), v)

    def test_avisos(self):
        idioma.mudar('en')
        try:
            for pt, en in (('Mate · Brancas vencem', 'Mate · White wins'), ('Pretas vencem por abandono', 'Black wins · resignation'), ('Defesa Siciliana', 'Sicilian Defense'),
                           ('Procurando adversário · 5+5', 'Looking for an opponent · 5+5'), ('Partidas de fulano', 'Games of fulano'), ('Diego', 'Diego')):self.assertEqual(idioma.dizer(pt), en)
            pgn = '[White "You"]\n[Black "Maia"]\n\n1. e4 *'
            self.assertIn('[White "Você"]', idioma.guardavel(pgn))
            self.assertEqual(idioma.traduzir(dict(pgn=idioma.guardavel(pgn), jogador='Você', n=[1, None])), dict(pgn=pgn, jogador='You', n=[1, None]))
        finally:idioma.mudar('pt')
        self.assertEqual(idioma.dizer('Diego vencem'), 'Diego vencem')
        with self.assertRaises(ValueError):idioma.mudar('fr')

    def test_oficial(self):
        """Sem escolha guardada, ou com uma que não existe, vale o português."""
        idioma.escolha().unlink(missing_ok=True)
        self.assertEqual(idioma.atual(), 'pt')
        idioma.escolha().write_text('xx')
        self.assertEqual(idioma.atual(), 'pt')

    def test_aberturas(self):
        ida, volta = idioma.nomes_de_abertura()
        for en, pt in volta.items():self.assertIn(pt, ida, en)
        self.assertGreater(len(volta), 3000)

    def test_professor(self):
        import professor
        self.assertEqual(professor.instrucoes(), professor.INSTRUCOES)
        idioma.mudar('en')
        try:self.assertTrue('Speak English' in professor.instrucoes() and 'Fale português' not in professor.instrucoes())
        finally:idioma.mudar('pt')


if __name__ == '__main__':unittest.main()
