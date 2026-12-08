# MeowLang
Uma linguagem de programação feita para a disciplina de autômatos.

O programa lê um arquivo `.meow` e roda três etapas, nesta ordem:

1. **Análise léxica:** tabela de tokens, tabela de símbolos e código reescrito com `id` e `num`.
2. **Análise sintática (LL(1)):** passo a passo do analisador com pilha e árvore de derivação.
3. **Interpretação:** executa o código e mostra o valor final das variáveis.

Se aparecer um erro léxico, sintático ou semântico, o programa mostra a mensagem com a linha e para.

## Requisitos

Python 3.9 ou mais novo. Só usa a biblioteca padrão, então não é preciso instalar nada.

## Uso

Na pasta do projeto:

```
python3 main.py arquivo.meow
```

A extensão não importa: um arquivo `.txt` com código MeowLang também funciona (`python3 main.py programa.txt`).

Exemplos incluídos:

```
python3 main.py exemplo.meow                    # código completo (219 passos)
python3 main.py trecho.meow                     # trecho curto (60 passos)
python3 main.py erros/sintatico_falta_purr.meow # um dos exemplos de erro
```

Na pasta `erros/` há um arquivo para cada tipo de erro: léxico, sintático e semântico.

Códigos de saída: `0` quando tudo dá certo, `1` quando o código `.meow` tem erro e `2` quando o arquivo não pode ser aberto.

## Testes

Na pasta do projeto:

```
python3 -m unittest -v
```

Os testes conferem os resultados esperados do código de exemplo:

- 75 tokens e 31 lexemas diferentes;
- tabela de símbolos com 4 variáveis e 10 números;
- 219 passos no código completo e 60 no trecho;
- os valores finais `vidas = 10`, `peso = 4.0`, `gato2 = 20` e `r2d2 = 5.0`.

Também testam as mensagens de erro e se a tabela M bate com os conjuntos FIRST e FOLLOW da gramática.

## Organização

| Arquivo | Conteúdo |
|---|---|
| `lexer.py` | Analisador léxico (autômato finito escrito à mão) e tabelas |
| `parser.py` | Gramática, tabela M, analisador preditivo LL(1) e árvore de derivação |
| `interpreter.py` | Interpretador que percorre a árvore de derivação |
| `main.py` | Roda as três etapas e imprime os resultados |
| `tests/` | Testes automatizados |
