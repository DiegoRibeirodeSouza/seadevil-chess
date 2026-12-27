# Contributing · Como participar

**English.** Open an issue, in English or Portuguese. For a bug, say what you did, what happened and what you expected, and paste the text from **Help → Program diagnostics** after reading it. For a large change, open an issue before writing code.

**Português.** Abra um aviso em Issues. Para um erro, conte o que você fez, o que aconteceu e o que esperava, e cole o texto de **Ajuda → Diagnóstico do programa** depois de lê-lo. Para uma mudança grande, converse antes de escrever o código.

## Building and testing · Montar e testar

```sh
python3 build.py              # src/ and amigo/ -> Gambito.html, Gambito.en.html and amigo.html
node tests/check.cjs
python3 -B tests/test_uci.py
python3 -B tests/test_regras.py
python3 -B tests/test_clube.py
python3 -B tests/test_idiomas.py # nothing left untranslated
python3 -B tests/test_malhas.py
python3 -B tests/navegador.py # real Chrome, needs python3-websockets and Stockfish
python3 tools/empacotar.py    # .deb, needs python3-pil, zstd and desktop-file-utils
```

New text on the screen is written in Portuguese in `src/`, with its English version in `idiomas/en.json`. Messages from the Python side go in `idiomas/servidor.en.json`. Corrections to the English are welcome.

Texto novo na tela é escrito em português em `src/`, com a versão em inglês em `idiomas/en.json`. Os avisos do lado do Python vão em `idiomas/servidor.en.json`.

`oficina/` holds the scripts that made the pieces and the icon, as a record. They need numpy, scipy, Pillow and, in part, FreeCAD and Blender, plus source photos that are not in the repository.

`oficina/` guarda, como registro, os programas que fizeram as peças e o ícone. Parte deles depende de fotos de origem que não estão aqui.

## Licence · Licença

By contributing you agree to license your work under the GPL, version 3 or later. Do not send code or art copied from projects with incompatible licences.

Ao contribuir, você concorda em licenciar o seu trabalho sob a GPL, versão 3 ou posterior. Não envie código nem arte copiados de projetos com licença incompatível.
