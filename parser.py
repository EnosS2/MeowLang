"""Analisador sintático preditivo LL(1) da MeowLang.

Usa as 32 produções e a tabela M da seção 4 do MEOWLANG.md, uma pilha e a
fita de tokens vinda do lexer. Enquanto analisa, registra cada passo
(pilha, fita, ação) e monta a árvore de derivação.
"""

EPSILON = "ε"
FIM = "$"

# (número) -> (lado esquerdo, lado direito). Lado direito vazio = ε.
PRODUCOES = {
    1: ("P", ["L"]),
    2: ("L", ["C", "L'"]),
    3: ("L'", ["C", "L'"]),
    4: ("L'", []),
    5: ("C", ["D"]),
    6: ("C", ["A"]),
    7: ("C", ["S"]),
    8: ("C", ["W"]),
    9: ("D", ["meow", "id", "D'"]),
    10: ("D'", ["=", "E", ";"]),
    11: ("D'", [";"]),
    12: ("A", ["id", "=", "E", ";"]),
    13: ("S", ["sniff", "(", "K", ")", "B", "S'"]),
    14: ("S'", ["hiss", "B"]),
    15: ("S'", []),
    16: ("W", ["chase", "(", "K", ")", "B"]),
    17: ("B", ["purr", "L", "nap"]),
    18: ("K", ["E", "R", "E"]),
    19: ("R", ["<"]),
    20: ("R", [">"]),
    21: ("R", ["=="]),
    22: ("E", ["T", "E'"]),
    23: ("E'", ["+", "T", "E'"]),
    24: ("E'", ["-", "T", "E'"]),
    25: ("E'", []),
    26: ("T", ["F", "T'"]),
    27: ("T'", ["*", "F", "T'"]),
    28: ("T'", ["/", "F", "T'"]),
    29: ("T'", []),
    30: ("F", ["id"]),
    31: ("F", ["num"]),
    32: ("F", ["(", "E", ")"]),
}

NAO_TERMINAIS = ["P", "L", "L'", "C", "D", "D'", "A", "S", "S'", "W", "B",
                 "K", "R", "E", "E'", "T", "T'", "F"]

# Colunas da tabela M, na ordem da seção 4.
TERMINAIS = ["meow", "id", "=", ";", "sniff", "(", ")", "hiss", "chase",
             "purr", "nap", "<", ">", "==", "+", "-", "*", "/", "num", FIM]

# Tabela M: linha = não-terminal no topo, coluna = próximo token.
# Célula ausente = erro sintático.
TABELA_M = {
    "P":  {"meow": 1, "id": 1, "sniff": 1, "chase": 1},
    "L":  {"meow": 2, "id": 2, "sniff": 2, "chase": 2},
    "L'": {"meow": 3, "id": 3, "sniff": 3, "chase": 3, "nap": 4, FIM: 4},
    "C":  {"meow": 5, "id": 6, "sniff": 7, "chase": 8},
    "D":  {"meow": 9},
    "D'": {"=": 10, ";": 11},
    "A":  {"id": 12},
    "S":  {"sniff": 13},
    "S'": {"meow": 15, "id": 15, "sniff": 15, "hiss": 14, "chase": 15,
           "nap": 15, FIM: 15},
    "W":  {"chase": 16},
    "B":  {"purr": 17},
    "K":  {"id": 18, "(": 18, "num": 18},
    "R":  {"<": 19, ">": 20, "==": 21},
    "E":  {"id": 22, "(": 22, "num": 22},
    "E'": {";": 25, ")": 25, "<": 25, ">": 25, "==": 25, "+": 23, "-": 24},
    "T":  {"id": 26, "(": 26, "num": 26},
    "T'": {";": 29, ")": 29, "<": 29, ">": 29, "==": 29, "+": 29, "-": 29,
           "*": 27, "/": 28},
    "F":  {"id": 30, "(": 32, "num": 31},
}


def texto_producao(n):
    esquerda, direita = PRODUCOES[n]
    return f"({n}) {esquerda} → {' '.join(direita) if direita else EPSILON}"


def simbolo_terminal(token):
    """Coluna da tabela M para um token. id e num usam o nome do token; os
    demais (palavras reservadas, operadores, ; ( ) =) usam o lexema, que é o
    que separa <, > e == dentro de op_rel e + - * / dentro de op_arit."""
    if token.tipo in ("id", "num"):
        return token.tipo
    return token.lexema


class ErroSintatico(Exception):
    def __init__(self, linha, encontrado, esperados):
        lista = ", ".join(f"'{e}'" for e in esperados)
        super().__init__(
            f"Erro sintático na linha {linha}: encontrado {encontrado}; "
            f"esperava {lista}")
        self.linha = linha
        self.encontrado = encontrado
        self.esperados = esperados


class No:
    """Nó da árvore de derivação. Não-terminais guardam a produção usada;
    folhas de terminal guardam o token casado."""

    def __init__(self, simbolo):
        self.simbolo = simbolo
        self.filhos = []
        self.producao = None
        self.token = None

    def rotulo(self):
        if self.token is not None and self.simbolo in ("id", "num"):
            return f"{self.simbolo} ({self.token.lexema})"
        return self.simbolo

    def para_texto(self):
        linhas = [self.rotulo()]
        self._desenhar_filhos(linhas, "")
        return "\n".join(linhas)

    def _desenhar_filhos(self, linhas, prefixo):
        for i, filho in enumerate(self.filhos):
            ultimo = i == len(self.filhos) - 1
            linhas.append(prefixo + ("└── " if ultimo else "├── ") + filho.rotulo())
            filho._desenhar_filhos(linhas, prefixo + ("    " if ultimo else "│   "))

    def folhas(self):
        if not self.filhos:
            return [self]
        resultado = []
        for f in self.filhos:
            resultado.extend(f.folhas())
        return resultado


class Passo:
    def __init__(self, numero, pilha, fita, acao):
        self.numero = numero
        self.pilha = pilha
        self.fita = fita
        self.acao = acao


class ResultadoSintatico:
    def __init__(self, passos, arvore):
        self.passos = passos
        self.arvore = arvore


def analisar(tokens):
    """Roda o analisador preditivo. Devolve os passos e a árvore, ou levanta
    ErroSintatico."""
    fita = [simbolo_terminal(t) for t in tokens] + [FIM]
    linha_fim = tokens[-1].linha if tokens else 1

    raiz = No("P")
    # A pilha guarda pares (símbolo, nó da árvore). Topo = fim da lista.
    pilha = [(FIM, None), ("P", raiz)]
    pos = 0
    passos = []

    while True:
        topo, no = pilha[-1]
        atual = fita[pos]
        registro = Passo(len(passos) + 1,
                         " ".join(s for s, _ in pilha),
                         " ".join(fita[pos:]),
                         None)
        passos.append(registro)

        if topo == FIM and atual == FIM:
            registro.acao = "aceita"
            return ResultadoSintatico(passos, raiz)

        token = tokens[pos] if pos < len(tokens) else None
        linha = token.linha if token else linha_fim
        encontrado = f"'{token.lexema}'" if token else "fim do arquivo"

        if topo == FIM or topo not in TABELA_M:
            # Topo é terminal (ou o $ do fundo com entrada sobrando).
            if topo != atual:
                raise ErroSintatico(linha, encontrado,
                                    ["fim do arquivo" if topo == FIM else topo])
            pilha.pop()
            no.token = token
            pos += 1
            registro.acao = f"casa {topo}"
        else:
            # Topo é não-terminal: consulta M[topo, atual].
            n = TABELA_M[topo].get(atual)
            if n is None:
                esperados = [t if t != FIM else "fim do arquivo"
                             for t in TERMINAIS if t in TABELA_M[topo]]
                raise ErroSintatico(linha, encontrado, esperados)
            pilha.pop()
            no.producao = n
            direita = PRODUCOES[n][1]
            if direita:
                no.filhos = [No(s) for s in direita]
                for filho in reversed(no.filhos):
                    pilha.append((filho.simbolo, filho))
            else:
                no.filhos = [No(EPSILON)]
            registro.acao = texto_producao(n)
