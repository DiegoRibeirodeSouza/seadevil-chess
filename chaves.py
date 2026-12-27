"""Chaves de API do professor e a do servidor de convites.

Ficam no chaveiro do sistema, o mesmo das senhas da sessão do Debian. Nunca vão para arquivo, registro nem para a tela.
Sem chaveiro, valem só até o Seadevil fechar.
"""
import os, re, threading

SERVICOS = {'claude': 'Claude', 'gpt': 'GPT', 'convites': 'servidor de convites'}
lock = threading.Lock()
memoria, cofre = {}, None


def chaveiro():
    """(biblioteca, esquema) do chaveiro, ou None. Abre só quando alguém precisa."""
    global cofre
    if cofre is None:
        cofre = False
        if 'GAMBITO_SEM_CHAVEIRO' not in os.environ:
            try:
                import gi
                gi.require_version('Secret', '1')
                from gi.repository import Secret
                cofre = (Secret, Secret.Schema.new('org.gambito.Professor', Secret.SchemaFlags.NONE, {'servico': Secret.SchemaAttributeType.STRING}))
            except (ImportError, ValueError):pass
    return cofre or None


def ler(servico):
    with lock:
        if servico not in memoria:
            memoria[servico] = ''
            c = chaveiro()
            if c:
                # Chaveiro trancado ou ausente não impede a conversa pela conta.
                try:memoria[servico] = c[0].password_lookup_sync(c[1], {'servico': servico}, None) or ''
                except Exception:pass
        return memoria[servico]


def conferir(servico, chave):
    if servico not in SERVICOS:raise ValueError('Serviço desconhecido.')
    if not re.fullmatch(r'[\x21-\x7e]{20,400}', chave):raise ValueError('Isso não parece uma chave de API. Copie a chave inteira, sem espaços.')
    if servico == 'convites':
        if not chave.startswith('sdv_'):raise ValueError('Isso não parece a chave do servidor de convites. Ela começa com sdv_.')
        return
    de = 'claude' if chave.startswith('sk-ant-') else 'gpt' if chave.startswith('sk-') else ''
    if not de:raise ValueError('Isso não parece uma chave de API. Ela começa com sk-.')
    if de != servico:raise ValueError('Esta chave é do ' + SERVICOS[de] + '. Cole no campo dele.')


def guardar(servico, chave):
    """Devolve True se ficou no chaveiro e False se vale só até fechar."""
    chave = str(chave).strip()
    conferir(servico, chave)
    with lock:
        memoria[servico] = chave
        c = chaveiro()
        if not c:return False
        try:return bool(c[0].password_store_sync(c[1], {'servico': servico}, c[0].COLLECTION_DEFAULT, 'Seadevil Chess: chave do ' + SERVICOS[servico], chave, None))
        except Exception:return False


def apagar(servico):
    if servico not in SERVICOS:raise ValueError('Serviço desconhecido.')
    with lock:
        c = chaveiro()
        if c:
            try:c[0].password_clear_sync(c[1], {'servico': servico}, None)
            except Exception:raise ValueError('O chaveiro do sistema não deixou apagar a chave. Abra o aplicativo Senhas e chaves e apague o item do Seadevil.')
        memoria[servico] = ''
