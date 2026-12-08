"""Analisador léxico da MeowLang.

O reconhecimento é feito por um único autômato finito determinístico (AFD),
escrito à mão como uma tabela de transições. Ele junta os autômatos das
figuras 1, 2 e 4 do trabalho num só, todos saindo do mesmo estado inicial q0.
As palavras reservadas (figura 3) são reconhecidas pelo caminho do
identificador e depois conferidas na tabela PALAVRAS_RESERVADAS.

Não é usada a biblioteca re: cada caractere é classificado por comparação
direta e o próximo estado sai do dicionário TRANSICOES.
"""

from collections import OrderedDict


class ErroLexico(Exception):
    def __init__(self, mensagem, linha):
        super().__init__(f"Erro léxico na linha {linha}: {mensagem}")
        self.linha = linha


class Token:
    """Cada token guarda: nome do token, lexema e linha."""

    def __init__(self, tipo, lexema, linha):
        self.tipo = tipo
        self.lexema = lexema
        self.linha = linha

    def __repr__(self):
        return f"Token({self.tipo!r}, {self.lexema!r}, linha={self.linha})"


PALAVRAS_RESERVADAS = {"meow", "sniff", "hiss", "chase", "purr", "nap"}

PADROES = {
    "id": "[a-zA-Z][a-zA-Z0-9]*",
    "num": "[0-9]+(\\.[0-9]+)?",
    "atrib": "=",
    "pv": ";",
    "ap": "\\(",
    "fp": "\\)",
}
# Operadores: o padrão depende do lexema (o + e o * precisam de escape).
PADROES_OPERADORES = {
    "+": "\\+", "-": "-", "*": "\\*", "/": "/",
    "<": "<", ">": ">", "==": "==",
}


def padrao_do_token(token):
    if token.tipo in PALAVRAS_RESERVADAS:
        return token.lexema
    if token.tipo in ("op_arit", "op_rel"):
        return PADROES_OPERADORES[token.lexema]
    return PADROES[token.tipo]


# ---------------------------------------------------------------------------
# O autômato
# ---------------------------------------------------------------------------

def e_letra(c):
    return ("a" <= c <= "z") or ("A" <= c <= "Z")


def e_digito(c):
    return "0" <= c <= "9"


def classe(c):
    """Rótulo da transição: 'letra', 'digito' ou o próprio caractere."""
    if e_letra(c):
        return "letra"
    if e_digito(c):
        return "digito"
    return c


# Estados:
#   q0           estado inicial
#   ID           leu letra (letra|digito)*                      (final: id)
#   NUM_INT      leu digito+                                    (final: num)
#   NUM_PONTO    leu digito+ .     -> precisa de mais um dígito (NÃO final)
#   NUM_FRAC     leu digito+ . digito+                          (final: num)
#   ATRIB        leu =                                          (final: atrib)
#   IGUAL        leu ==                                         (final: op_rel)
#   OP_ARIT      leu + - * /                                    (final: op_arit)
#   OP_REL       leu < >                                        (final: op_rel)
#   PV, AP, FP   leu ; ( )                                      (finais)
TRANSICOES = {
    ("q0", "letra"): "ID",
    ("ID", "letra"): "ID",
    ("ID", "digito"): "ID",

    ("q0", "digito"): "NUM_INT",
    ("NUM_INT", "digito"): "NUM_INT",
    ("NUM_INT", "."): "NUM_PONTO",
    ("NUM_PONTO", "digito"): "NUM_FRAC",
    ("NUM_FRAC", "digito"): "NUM_FRAC",

    ("q0", "="): "ATRIB",
    ("ATRIB", "="): "IGUAL",   # lexema mais longo: == em vez de =

    ("q0", "+"): "OP_ARIT",
    ("q0", "-"): "OP_ARIT",
    ("q0", "*"): "OP_ARIT",
    ("q0", "/"): "OP_ARIT",
    ("q0", "<"): "OP_REL",
    ("q0", ">"): "OP_REL",
    ("q0", ";"): "PV",
    ("q0", "("): "AP",
    ("q0", ")"): "FP",
}

# Estado final -> nome do token devolvido.
ESTADOS_FINAIS = {
    "ID": "id",
    "NUM_INT": "num",
    "NUM_FRAC": "num",
    "ATRIB": "atrib",
    "IGUAL": "op_rel",
    "OP_ARIT": "op_arit",
    "OP_REL": "op_rel",
    "PV": "pv",
    "AP": "ap",
    "FP": "fp",
}

ESPACOS = (" ", "\t", "\r", "\n")


class Lexer:
    def __init__(self, codigo):
        self.codigo = codigo
        self.pos = 0
        self.linha = 1

    def _atual(self):
        return self.codigo[self.pos] if self.pos < len(self.codigo) else ""

    def tokenizar(self):
        tokens = []
        while self.pos < len(self.codigo):
            c = self._atual()
            if c in ESPACOS:
                if c == "\n":
                    self.linha += 1
                self.pos += 1
                continue
            tokens.append(self._proximo_token())
        return tokens

    def _proximo_token(self):
        """Roda o AFD a partir de q0 e devolve o token mais longo possível."""
        inicio = self.pos
        estado = "q0"
        while True:
            c = self._atual()
            proximo = TRANSICOES.get((estado, classe(c))) if c else None
            if proximo is None:
                break           # sem transição: o autômato para aqui
            estado = proximo
            self.pos += 1

        lexema = self.codigo[inicio:self.pos]

        if estado == "q0":
            self._erro_caractere_invalido()
        if estado not in ESTADOS_FINAIS:
            # Só NUM_PONTO não é final: leu "4." e não veio dígito.
            raise ErroLexico(
                f"número '{lexema}' sem dígito depois do ponto "
                "(o ponto precisa de dígito dos dois lados)", self.linha)

        tipo = ESTADOS_FINAIS[estado]

        if tipo == "num" and e_letra(self._atual()):
            # Ex.: 2gatos. Um número colado numa letra não forma token válido.
            while e_letra(self._atual()) or e_digito(self._atual()):
                self.pos += 1
            palavra = self.codigo[inicio:self.pos]
            raise ErroLexico(
                f"'{palavra}' é inválido: identificador não pode começar com "
                "dígito", self.linha)

        if tipo == "id" and lexema in PALAVRAS_RESERVADAS:
            tipo = lexema   # a palavra reservada é o próprio token

        return Token(tipo, lexema, self.linha)

    def _erro_caractere_invalido(self):
        c = self._atual()
        proximo = self.codigo[self.pos + 1] if self.pos + 1 < len(self.codigo) else ""
        if c == "." and e_digito(proximo):
            raise ErroLexico(
                "número começando com ponto (o ponto precisa de dígito dos "
                "dois lados; escreva 0.5 em vez de .5)", self.linha)
        raise ErroLexico(f"caractere inválido '{c}'", self.linha)


def tokenizar(codigo):
    return Lexer(codigo).tokenizar()


# ---------------------------------------------------------------------------
# Tabelas derivadas da lista de tokens
# ---------------------------------------------------------------------------

def tabela_de_lexemas(tokens):
    """Cada lexema diferente uma vez, na ordem em que aparece pela primeira
    vez: [token, lexema, padrão, linhas, ocorrências] (seção 2.3)."""
    vistos = OrderedDict()
    for t in tokens:
        if t.lexema not in vistos:
            vistos[t.lexema] = [t, [], 0]
        entrada = vistos[t.lexema]
        if t.linha not in entrada[1]:
            entrada[1].append(t.linha)
        entrada[2] += 1
    return [(t.tipo, lex, padrao_do_token(t), linhas, n)
            for lex, (t, linhas, n) in vistos.items()]


def tabela_de_simbolos(tokens):
    """Variáveis primeiro, depois números, cada grupo na ordem da primeira
    aparição (como na seção 2.4). Linhas: [entrada, lexema, categoria, tipo,
    linhas]."""
    variaveis = OrderedDict()
    numeros = OrderedDict()
    for t in tokens:
        if t.tipo == "id":
            grupo = variaveis
        elif t.tipo == "num":
            grupo = numeros
        else:
            continue
        linhas = grupo.setdefault(t.lexema, [])
        if t.linha not in linhas:
            linhas.append(t.linha)

    tabela = []
    for lexema, linhas in variaveis.items():
        tabela.append([len(tabela) + 1, lexema, "Variável", "Dinâmico", linhas])
    for lexema, linhas in numeros.items():
        tipo = "Fracionário" if "." in lexema else "Inteiro"
        tabela.append([len(tabela) + 1, lexema, "Número", tipo, linhas])
    return tabela


def codigo_reescrito(codigo, tokens):
    """Mesmo código com id e num no lugar de nomes e números. Mantém as
    quebras de linha e o recuo de cada linha."""
    linhas_originais = codigo.split("\n")
    por_linha = {}
    for t in tokens:
        simbolo = t.tipo if t.tipo in ("id", "num") else t.lexema
        por_linha.setdefault(t.linha, []).append(simbolo)

    saida = []
    for n, original in enumerate(linhas_originais, start=1):
        if n in por_linha:
            recuo = original[:len(original) - len(original.lstrip(" \t"))]
            saida.append(recuo + " ".join(por_linha[n]))
        else:
            saida.append("")
    while saida and saida[-1] == "":
        saida.pop()
    return "\n".join(saida)
