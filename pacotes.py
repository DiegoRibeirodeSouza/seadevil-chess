"""Lê o texto das partidas de dentro de .7z, .rar e .zip com a libarchive do sistema, sem extrair nada para o disco."""
import ctypes, ctypes.util, io


def _lib():
    try:lib = ctypes.CDLL('libarchive.so.13')
    except OSError:
        nome = ctypes.util.find_library('archive')
        if not nome:raise ValueError('Falta o pacote libarchive13. Instale com: sudo apt install libarchive13t64') from None
        lib = ctypes.CDLL(nome)
    for f in ('archive_read_new', 'archive_entry_pathname', 'archive_error_string'):getattr(lib, f).restype = ctypes.c_void_p if f == 'archive_read_new' else ctypes.c_char_p
    lib.archive_read_data.restype = ctypes.c_ssize_t
    lib.archive_read_data.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    lib.archive_read_open_filename.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t]
    lib.archive_read_next_header.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    for f in ('archive_entry_pathname', 'archive_error_string', 'archive_read_support_filter_all', 'archive_read_support_format_all', 'archive_read_free'):getattr(lib, f).argtypes = [ctypes.c_void_p]
    return lib


class Pacote(io.RawIOBase):
    """Todos os .pgn do pacote, um depois do outro."""
    def __init__(self, f):
        self.lib = _lib()
        self.a = self.lib.archive_read_new()
        self.lib.archive_read_support_filter_all(self.a)
        self.lib.archive_read_support_format_all(self.a)
        self.dentro = self.algum = False
        if self.lib.archive_read_open_filename(self.a, str(f).encode(), 1 << 16):self.falhar()

    def falhar(self):
        raise ValueError('Arquivo compactado com defeito.')

    def readable(self):return True

    def proximo(self):
        entrada = ctypes.c_void_p()
        while True:
            r = self.lib.archive_read_next_header(self.a, ctypes.byref(entrada))
            if r == 1:
                if not self.algum:raise ValueError('O arquivo compactado não tem PGN.')
                return False
            if r < -20:self.falhar()
            nome = self.lib.archive_entry_pathname(entrada) or b''
            if nome.lower().endswith(b'.pgn'):
                self.dentro = self.algum = True
                return True

    def readinto(self, b):
        while True:
            if not self.dentro and not self.proximo():return 0
            n = self.lib.archive_read_data(self.a, (ctypes.c_char * len(b)).from_buffer(b), len(b))
            if n < 0:self.falhar()
            if n:return n
            # Uma quebra entre um arquivo e outro, para a última linha de um não grudar na primeira do seguinte.
            self.dentro = False
            b[:1] = b'\n'
            return 1

    def close(self):
        if not self.closed and getattr(self, 'a', None):
            self.lib.archive_read_free(self.a)
            self.a = None
        super().close()


def linhas(f):return io.BufferedReader(Pacote(f), 1 << 17)
