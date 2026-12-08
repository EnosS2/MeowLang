"""Interpretador da MeowLang.

Executa o programa percorrendo a própria árvore de derivação gerada pelo
parser (seção 5 do MEOWLANG.md). Cada nó de não-terminal sabe qual produção
foi usada (no.producao), e é por ela que o interpretador decide o que fazer.
"""


class ErroSemantico(Exception):
    def __init__(self, mensagem, linha):
        super().__init__(f"Erro semântico na linha {linha}: {mensagem}")
        self.linha = linha


SEM_VALOR = object()   # variável declarada com "meow x;" e ainda sem valor


def formatar_valor(valor):
    if valor is SEM_VALOR:
        return "(sem valor)"
    return repr(valor)    # 10 -> "10", 4.0 -> "4.0"


class Interpretador:
    def __init__(self):
        # Escopo único: nome -> valor, na ordem de declaração.
        self.variaveis = {}

    def executar(self, arvore):
        # P -> L
        self._lista(arvore.filhos[0])
        return self.variaveis

    # ---- comandos ---------------------------------------------------------

    def _lista(self, no):
        # L -> C L'   e   L' -> C L' | ε
        while no.producao in (2, 3):
            self._comando(no.filhos[0])
            no = no.filhos[1]

    def _comando(self, no):
        # C -> D | A | S | W
        filho = no.filhos[0]
        {"D": self._declaracao, "A": self._atribuicao,
         "S": self._condicional, "W": self._repeticao}[filho.simbolo](filho)

    def _declaracao(self, no):
        # D -> meow id D'
        token_id = no.filhos[1].token
        nome = token_id.lexema
        if nome in self.variaveis:
            raise ErroSemantico(f"variável '{nome}' já foi declarada", token_id.linha)
        resto = no.filhos[2]
        if resto.producao == 10:          # D' -> = E ;
            self.variaveis[nome] = self._expressao(resto.filhos[1])
        else:                             # D' -> ;
            self.variaveis[nome] = SEM_VALOR

    def _atribuicao(self, no):
        # A -> id = E ;
        token_id = no.filhos[0].token
        nome = token_id.lexema
        if nome not in self.variaveis:
            raise ErroSemantico(
                f"variável '{nome}' não foi declarada (use meow {nome} = ...;)",
                token_id.linha)
        self.variaveis[nome] = self._expressao(no.filhos[2])

    def _condicional(self, no):
        # S -> sniff ( K ) B S'
        _, _, cond, _, bloco, senao = no.filhos
        if self._condicao(cond):
            self._bloco(bloco)
        elif senao.producao == 14:        # S' -> hiss B
            self._bloco(senao.filhos[1])

    def _repeticao(self, no):
        # W -> chase ( K ) B
        _, _, cond, _, bloco = no.filhos
        while self._condicao(cond):
            self._bloco(bloco)

    def _bloco(self, no):
        # B -> purr L nap
        self._lista(no.filhos[1])

    # ---- expressões -------------------------------------------------------

    def _condicao(self, no):
        # K -> E R E
        esquerda = self._expressao(no.filhos[0])
        operador = no.filhos[1].filhos[0].token.lexema
        direita = self._expressao(no.filhos[2])
        if operador == "<":
            return esquerda < direita
        if operador == ">":
            return esquerda > direita
        return esquerda == direita

    def _expressao(self, no):
        # E -> T E'   com   E' -> + T E' | - T E' | ε
        # Percorre a cadeia de E' da esquerda para a direita, acumulando:
        # isso dá a associatividade à esquerda (10 - 2 - 3 = 5).
        valor = self._termo(no.filhos[0])
        resto = no.filhos[1]
        while resto.producao != 25:
            op = resto.filhos[0].token
            valor = self._aplicar(valor, op, self._termo(resto.filhos[1]))
            resto = resto.filhos[2]
        return valor

    def _termo(self, no):
        # T -> F T'   com   T' -> * F T' | / F T' | ε
        valor = self._fator(no.filhos[0])
        resto = no.filhos[1]
        while resto.producao != 29:
            op = resto.filhos[0].token
            valor = self._aplicar(valor, op, self._fator(resto.filhos[1]))
            resto = resto.filhos[2]
        return valor

    def _fator(self, no):
        # F -> id | num | ( E )
        if no.producao == 30:
            token = no.filhos[0].token
            nome = token.lexema
            if nome not in self.variaveis:
                raise ErroSemantico(f"variável '{nome}' não foi declarada", token.linha)
            valor = self.variaveis[nome]
            if valor is SEM_VALOR:
                raise ErroSemantico(f"variável '{nome}' foi usada sem ter valor", token.linha)
            return valor
        if no.producao == 31:
            lexema = no.filhos[0].token.lexema
            return float(lexema) if "." in lexema else int(lexema)
        return self._expressao(no.filhos[1])

    @staticmethod
    def _aplicar(a, op, b):
        # int com int em + - * dá int; se um lado for float, o Python já dá
        # float. A / do Python sempre devolve float, como pede a seção 5.
        if op.lexema == "+":
            return a + b
        if op.lexema == "-":
            return a - b
        if op.lexema == "*":
            return a * b
        if b == 0:
            raise ErroSemantico("divisão por zero", op.linha)
        return a / b


def executar(arvore):
    return Interpretador().executar(arvore)
