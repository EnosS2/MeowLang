"""Uso: python main.py arquivo.meow

Roda, em ordem, a análise léxica, a análise sintática LL(1) e a
interpretação. Para na primeira etapa que encontrar um erro.
"""

import sys

from lexer import (ErroLexico, padrao_do_token, tabela_de_lexemas,
                   tabela_de_simbolos, codigo_reescrito, tokenizar)
from parser import ErroSintatico, analisar
from interpreter import ErroSemantico, executar, formatar_valor


def titulo(texto):
    print()
    print("=" * 70)
    print(texto)
    print("=" * 70)


def subtitulo(texto):
    print()
    print(f"--- {texto} ---")


def imprimir_tabela(cabecalho, linhas):
    linhas = [[str(c) for c in linha] for linha in linhas]
    larguras = [len(c) for c in cabecalho]
    for linha in linhas:
        larguras = [max(l, len(c)) for l, c in zip(larguras, linha)]

    def formatar(celulas):
        return " | ".join(c.ljust(l) for c, l in zip(celulas, larguras)).rstrip()

    print(formatar(cabecalho))
    print("-+-".join("-" * l for l in larguras))
    for linha in linhas:
        print(formatar(linha))


def juntar(linhas):
    return ", ".join(str(n) for n in linhas)


def fase_lexica(codigo):
    titulo("1. ANÁLISE LÉXICA")
    tokens = tokenizar(codigo)

    subtitulo(f"Tokens ({len(tokens)})")
    imprimir_tabela(["#", "Token", "Lexema", "Padrão", "Linha"],
                    [[i, t.tipo, t.lexema, padrao_do_token(t), t.linha]
                     for i, t in enumerate(tokens, start=1)])

    lexemas = tabela_de_lexemas(tokens)
    subtitulo(f"Lexemas diferentes ({len(lexemas)})")
    imprimir_tabela(["Token", "Lexema", "Padrão", "Linhas", "Ocorrências"],
                    [[tipo, lex, padrao, juntar(linhas), n]
                     for tipo, lex, padrao, linhas, n in lexemas])

    subtitulo("Tabela de símbolos")
    imprimir_tabela(["Entrada", "Lexema", "Categoria", "Tipo", "Linhas"],
                    [[e, lex, cat, tipo, juntar(linhas)]
                     for e, lex, cat, tipo, linhas in tabela_de_simbolos(tokens)])

    subtitulo("Código reescrito com id e num")
    for n, linha in enumerate(codigo_reescrito(codigo, tokens).split("\n"), start=1):
        print(f"{n:>3}  {linha}")
    return tokens


def fase_sintatica(tokens):
    titulo("2. ANÁLISE SINTÁTICA (LL(1))")
    resultado = analisar(tokens)

    subtitulo(f"Passo a passo ({len(resultado.passos)} passos)")
    imprimir_tabela(["Passo", "Pilha", "Fita de entrada", "Saída/produção"],
                    [[p.numero, p.pilha, p.fita, p.acao] for p in resultado.passos])
    print()
    print("Resultado: programa aceito, está sintaticamente correto.")

    subtitulo("Árvore de derivação")
    print(resultado.arvore.para_texto())
    return resultado.arvore


def fase_interpretacao(arvore):
    titulo("3. INTERPRETAÇÃO")
    variaveis = executar(arvore)
    subtitulo("Valor final das variáveis")
    if not variaveis:
        print("(nenhuma variável declarada)")
    for nome, valor in variaveis.items():
        print(f"{nome} = {formatar_valor(valor)}")


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) != 2:
        print("Uso: python main.py arquivo.meow", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as arquivo:
            codigo = arquivo.read()
    except OSError as erro:
        print(f"Não foi possível abrir '{argv[1]}': {erro.strerror}", file=sys.stderr)
        return 2

    try:
        tokens = fase_lexica(codigo)
        arvore = fase_sintatica(tokens)
        fase_interpretacao(arvore)
    except (ErroLexico, ErroSintatico, ErroSemantico) as erro:
        print()
        print(erro)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
