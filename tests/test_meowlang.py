"""Testes da MeowLang. Rodar da raiz do projeto: python3 -m unittest -v"""

import os
import subprocess
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from lexer import (ErroLexico, tabela_de_lexemas, tabela_de_simbolos,  # noqa: E402
                   codigo_reescrito, tokenizar)
from parser import (ErroSintatico, EPSILON, FIM, NAO_TERMINAIS,  # noqa: E402
                    PRODUCOES, TABELA_M, analisar)
from interpreter import ErroSemantico, SEM_VALOR, executar  # noqa: E402


def ler(caminho):
    with open(os.path.join(RAIZ, caminho), encoding="utf-8") as f:
        return f.read()


def rodar(codigo):
    return executar(analisar(tokenizar(codigo)).arvore)


EXEMPLO = ler("exemplo.meow")
TRECHO = ler("trecho.meow")


class TestLexico(unittest.TestCase):
    def setUp(self):
        self.tokens = tokenizar(EXEMPLO)

    def test_75_tokens(self):
        self.assertEqual(len(self.tokens), 75)

    def test_31_lexemas_diferentes(self):
        self.assertEqual(len(tabela_de_lexemas(self.tokens)), 31)

    def test_tabela_de_lexemas_confere_com_secao_2_3(self):
        tabela = {lex: (tipo, linhas, n)
                  for tipo, lex, _, linhas, n in tabela_de_lexemas(self.tokens)}
        self.assertEqual(tabela["meow"], ("meow", [1, 2, 3, 14], 4))
        self.assertEqual(tabela["vidas"], ("id", [1, 4, 10, 11], 5))
        self.assertEqual(tabela["="], ("atrib", [1, 2, 4, 6, 8, 11, 14], 7))
        self.assertEqual(tabela[";"], ("pv", [1, 2, 3, 4, 6, 8, 11, 14], 8))
        self.assertEqual(tabela["peso"], ("id", [2, 5, 6, 8], 6))
        self.assertEqual(tabela["2"], ("num", [4, 8], 2))
        self.assertEqual(tabela["=="], ("op_rel", [13], 1))
        self.assertEqual(tabela["nap"], ("nap", [7, 9, 12, 15], 4))

    def test_tabela_de_simbolos(self):
        tabela = tabela_de_simbolos(self.tokens)
        variaveis = [lex for _, lex, cat, _, _ in tabela if cat == "Variável"]
        numeros = [lex for _, lex, cat, _, _ in tabela if cat == "Número"]
        self.assertEqual(variaveis, ["vidas", "peso", "gato2", "r2d2"])
        self.assertEqual(numeros, ["7", "4.5", "3", "2", "4.0", "0.5", "10",
                                   "1", "20", "0.25"])
        self.assertEqual(tabela[0], [1, "vidas", "Variável", "Dinâmico", [1, 4, 10, 11]])
        self.assertEqual(tabela[7], [8, "2", "Número", "Inteiro", [4, 8]])
        self.assertEqual(tabela[8], [9, "4.0", "Número", "Fracionário", [5]])

    def test_codigo_reescrito(self):
        esperado = "\n".join([
            "meow id = num ;",
            "meow id = num ;",
            "meow id ;",
            "id = ( id + num ) * num ;",
            "sniff ( id > num ) purr",
            "    id = id - num ;",
            "nap hiss purr",
            "    id = id / num ;",
            "nap",
            "chase ( id < num ) purr",
            "    id = id + num ;",
            "nap",
            "sniff ( id == num ) purr",
            "    meow id = id * num ;",
            "nap",
        ])
        self.assertEqual(codigo_reescrito(EXEMPLO, self.tokens), esperado)

    def test_palavra_reservada_x_identificador(self):
        tipos = [t.tipo for t in tokenizar("meow meows nap napa")]
        self.assertEqual(tipos, ["meow", "id", "nap", "id"])

    def test_lexema_mais_longo_para_igual(self):
        tokens = tokenizar("x == y = z")
        self.assertEqual([(t.tipo, t.lexema) for t in tokens],
                         [("id", "x"), ("op_rel", "=="), ("id", "y"),
                          ("atrib", "="), ("id", "z")])

    def test_negativo_sao_dois_tokens(self):
        self.assertEqual([t.tipo for t in tokenizar("-5")], ["op_arit", "num"])

    def test_linhas_dos_tokens(self):
        self.assertEqual([t.linha for t in tokenizar("a\n\n  b\nc")], [1, 3, 4])

    def test_erros_lexicos(self):
        casos = [
            ("meow 2gatos = 1;", "identificador não pode começar com dígito"),
            ("meow x = 4.;", "sem dígito depois do ponto"),
            ("meow x = 1 ! 2;", "caractere inválido '!'"),
            ("meow x = .5;", "número começando com ponto"),
            ("meow meu_gato;", "caractere inválido '_'"),
            ("meow gatão;", "caractere inválido 'ã'"),
        ]
        for codigo, trecho in casos:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErroLexico) as ctx:
                    tokenizar(codigo)
                self.assertIn(trecho, str(ctx.exception))

    def test_erro_lexico_informa_a_linha(self):
        with self.assertRaises(ErroLexico) as ctx:
            tokenizar("meow a = 1;\nmeow b = 2;\nmeow c = {;")
        self.assertEqual(ctx.exception.linha, 3)

    def test_lexer_nao_usa_re(self):
        codigo = ler("lexer.py")
        self.assertNotIn("import re", codigo)
        self.assertNotIn("from re ", codigo)


# Coluna "Saída/produção" da seção 3.3 do trabalho, passo 1 a 60.
ACOES_TRECHO = [
    "(1) P → L", "(2) L → C L'", "(5) C → D", "(9) D → meow id D'",
    "casa meow", "casa id", "(10) D' → = E ;", "casa =", "(22) E → T E'",
    "(26) T → F T'", "(31) F → num", "casa num", "(29) T' → ε",
    "(25) E' → ε", "casa ;", "(3) L' → C L'", "(8) C → W",
    "(16) W → chase ( K ) B", "casa chase", "casa (", "(18) K → E R E",
    "(22) E → T E'", "(26) T → F T'", "(30) F → id", "casa id",
    "(29) T' → ε", "(25) E' → ε", "(19) R → <", "casa <", "(22) E → T E'",
    "(26) T → F T'", "(31) F → num", "casa num", "(29) T' → ε",
    "(25) E' → ε", "casa )", "(17) B → purr L nap", "casa purr",
    "(2) L → C L'", "(6) C → A", "(12) A → id = E ;", "casa id", "casa =",
    "(22) E → T E'", "(26) T → F T'", "(30) F → id", "casa id",
    "(29) T' → ε", "(23) E' → + T E'", "casa +", "(26) T → F T'",
    "(31) F → num", "casa num", "(29) T' → ε", "(25) E' → ε", "casa ;",
    "(4) L' → ε", "casa nap", "(4) L' → ε", "aceita",
]


class TestSintatico(unittest.TestCase):
    def test_codigo_completo_aceito_em_219_passos(self):
        resultado = analisar(tokenizar(EXEMPLO))
        self.assertEqual(len(resultado.passos), 219)
        self.assertEqual(resultado.passos[-1].acao, "aceita")

    def test_trecho_aceito_em_60_passos(self):
        passos = analisar(tokenizar(TRECHO)).passos
        self.assertEqual(len(passos), 60)
        self.assertEqual(passos[-1].numero, 60)
        self.assertEqual(passos[-1].acao, "aceita")

    def test_trecho_igual_ao_passo_a_passo_do_trabalho(self):
        passos = analisar(tokenizar(TRECHO)).passos
        self.assertEqual([p.acao for p in passos], ACOES_TRECHO)
        fita = "meow id = num ; chase ( id < num ) purr id = id + num ; nap $"
        self.assertEqual((passos[0].pilha, passos[0].fita), ("$ P", fita))
        self.assertEqual(passos[18].pilha, "$ L' B ) K ( chase")
        self.assertEqual(passos[41].pilha, "$ L' nap L' ; E = id")
        self.assertEqual((passos[59].pilha, passos[59].fita), ("$", "$"))

    def test_folhas_da_arvore_refazem_a_fita(self):
        tokens = tokenizar(EXEMPLO)
        arvore = analisar(tokens).arvore
        folhas = [f for f in arvore.folhas() if f.simbolo != EPSILON]
        self.assertEqual([f.token for f in folhas], tokens)

    def test_arvore_mostra_lexema_de_id_e_num(self):
        texto = analisar(tokenizar(TRECHO)).arvore.para_texto()
        self.assertIn("id (vidas)", texto)
        self.assertIn("num (7)", texto)
        self.assertTrue(texto.startswith("P\n└── L\n"))

    def test_tabela_m_bate_com_first_e_follow(self):
        """Recalcula a tabela M a partir das 32 produções e compara com a
        tabela copiada da seção 4 (e confirma que nenhuma célula tem duas
        produções)."""
        first = {a: set() for a in NAO_TERMINAIS}

        def first_seq(seq):
            resultado = set()
            for s in seq:
                f = first[s] if s in first else {s}
                resultado |= f - {EPSILON}
                if EPSILON not in f:
                    return resultado
            return resultado | {EPSILON}

        mudou = True
        while mudou:
            mudou = False
            for a, alfa in PRODUCOES.values():
                novo = first_seq(alfa)
                if not novo <= first[a]:
                    first[a] |= novo
                    mudou = True

        follow = {a: set() for a in NAO_TERMINAIS}
        follow["P"].add(FIM)
        mudou = True
        while mudou:
            mudou = False
            for a, alfa in PRODUCOES.values():
                for i, b in enumerate(alfa):
                    if b not in follow:
                        continue
                    resto = first_seq(alfa[i + 1:])
                    novo = (resto - {EPSILON}) | (follow[a] if EPSILON in resto else set())
                    if not novo <= follow[b]:
                        follow[b] |= novo
                        mudou = True

        self.assertEqual(follow["B"], {"meow", "id", "sniff", "hiss", "chase", "nap", FIM})
        self.assertEqual(follow["F"], {";", ")", "<", ">", "==", "+", "-", "*", "/"})

        calculada = {a: {} for a in NAO_TERMINAIS}
        for n, (a, alfa) in PRODUCOES.items():
            f = first_seq(alfa)
            colunas = (f - {EPSILON}) | (follow[a] if EPSILON in f else set())
            for t in colunas:
                self.assertNotIn(t, calculada[a], f"conflito em M[{a}, {t}]")
                calculada[a][t] = n
        self.assertEqual(calculada, TABELA_M)

    def test_erro_falta_id(self):
        with self.assertRaises(ErroSintatico) as ctx:
            analisar(tokenizar("meow = x 7;"))
        self.assertEqual(ctx.exception.esperados, ["id"])
        self.assertEqual(ctx.exception.linha, 1)

    def test_erro_falta_purr(self):
        with self.assertRaises(ErroSintatico) as ctx:
            analisar(tokenizar("sniff (x > 1) x = 2; nap"))
        self.assertEqual(ctx.exception.esperados, ["purr"])
        self.assertIn("encontrado 'x'", str(ctx.exception))

    def test_erro_lista_colunas_preenchidas_da_linha_m(self):
        with self.assertRaises(ErroSintatico) as ctx:
            analisar(tokenizar("meow x = ;"))
        self.assertEqual(ctx.exception.esperados, ["id", "(", "num"])

    def test_erro_bloco_vazio_e_fim_inesperado(self):
        with self.assertRaises(ErroSintatico):
            analisar(tokenizar("chase (x < 1) purr nap"))
        with self.assertRaises(ErroSintatico) as ctx:
            analisar(tokenizar("meow x = 1;\nchase (x < 2) purr\n  x = x + 1;"))
        self.assertIn("fim do arquivo", str(ctx.exception))
        self.assertEqual(ctx.exception.linha, 3)
        with self.assertRaises(ErroSintatico):
            analisar(tokenizar(""))


class TestInterpretacao(unittest.TestCase):
    def test_execucao_do_exemplo(self):
        variaveis = rodar(EXEMPLO)
        self.assertEqual(list(variaveis), ["vidas", "peso", "gato2", "r2d2"])
        esperado = {"vidas": (10, int), "peso": (4.0, float),
                    "gato2": (20, int), "r2d2": (5.0, float)}
        for nome, (valor, tipo) in esperado.items():
            with self.subTest(nome=nome):
                self.assertEqual(variaveis[nome], valor)
                self.assertIs(type(variaveis[nome]), tipo)

    def test_senao(self):
        v = rodar("meow p = 3.0;\nsniff (p > 4.0) purr p = 1; nap hiss purr p = p / 2; nap")
        self.assertEqual(v["p"], 1.5)

    def test_precedencia_e_associatividade(self):
        v = rodar("meow a = 2 + 3 * 4; meow b = 10 - 2 - 3; meow c = (2 + 3) * 4;"
                  "meow d = 8 / 2 / 2;")
        self.assertEqual((v["a"], v["b"], v["c"], v["d"]), (14, 5, 20, 2.0))

    def test_tipos_numericos(self):
        v = rodar("meow a = 1 + 2; meow b = 1 + 2.0; meow c = 4 / 2; meow d = 0 - 5;")
        self.assertIs(type(v["a"]), int)
        self.assertIs(type(v["b"]), float)
        self.assertIs(type(v["c"]), float)
        self.assertEqual(v["d"], -5)

    def test_escopo_global(self):
        v = rodar("meow x = 1; sniff (x == 1) purr meow y = 2; nap meow z = y + 1;")
        self.assertEqual(v["z"], 3)

    def test_declarada_sem_valor(self):
        self.assertIs(rodar("meow g;")["g"], SEM_VALOR)

    def test_erros_semanticos(self):
        casos = [
            ("x = 5;", "'x' não foi declarada", 1),
            ("meow a = 1;\nmeow b = c;", "'c' não foi declarada", 2),
            ("meow a = 1;\nmeow a = 2;", "'a' já foi declarada", 2),
            ("meow a;\nmeow b = a + 1;", "'a' foi usada sem ter valor", 2),
            ("meow a = 1;\nmeow b = a / (a - 1);", "divisão por zero", 2),
            ("meow i = 0;\nchase (i < 2) purr\n  meow j = i;\n  i = i + 1;\nnap",
             "'j' já foi declarada", 3),
        ]
        for codigo, trecho, linha in casos:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErroSemantico) as ctx:
                    rodar(codigo)
                self.assertIn(trecho, str(ctx.exception))
                self.assertEqual(ctx.exception.linha, linha)


class TestProgramaPrincipal(unittest.TestCase):
    def executar_main(self, arquivo):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, "main.py", arquivo], cwd=RAIZ,
                              capture_output=True, text=True, encoding="utf-8",
                              env=env)

    def test_exemplo(self):
        r = self.executar_main("exemplo.meow")
        self.assertEqual(r.returncode, 0, r.stderr)
        for trecho in ["Tokens (75)", "Lexemas diferentes (31)",
                       "Passo a passo (219 passos)", "vidas = 10",
                       "peso = 4.0", "gato2 = 20", "r2d2 = 5.0"]:
            self.assertIn(trecho, r.stdout)

    def test_arquivos_de_erro(self):
        casos = {
            "erros/lexico_identificador_com_numero.meow":
                "Erro léxico na linha 1: '2gatos' é inválido",
            "erros/lexico_numero_sem_decimal.meow":
                "Erro léxico na linha 1: número '4.' sem dígito depois do ponto",
            "erros/lexico_caractere_invalido.meow":
                "Erro léxico na linha 1: caractere inválido '!'",
            "erros/sintatico_falta_id.meow":
                "Erro sintático na linha 1: encontrado '='; esperava 'id'",
            "erros/sintatico_falta_purr.meow":
                "Erro sintático na linha 1: encontrado 'x'; esperava 'purr'",
            "erros/semantico_nao_declarada.meow":
                "Erro semântico na linha 1: variável 'x' não foi declarada",
        }
        for arquivo, mensagem in casos.items():
            with self.subTest(arquivo=arquivo):
                r = self.executar_main(arquivo)
                self.assertEqual(r.returncode, 1)
                self.assertIn(mensagem, r.stdout)
                self.assertNotIn("Traceback", r.stdout + r.stderr)

    def test_erro_para_as_etapas_seguintes(self):
        r = self.executar_main("erros/sintatico_falta_purr.meow")
        self.assertIn("1. ANÁLISE LÉXICA", r.stdout)
        self.assertNotIn("3. INTERPRETAÇÃO", r.stdout)

    def test_arquivo_inexistente(self):
        r = self.executar_main("nao_existe.meow")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
