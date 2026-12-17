# Bibliotecas para o parser, a árvore sintática e os arquivos de teste.
from lark import Lark, Tree, Token
from lark.tree import *
from pathlib import Path

# Gramática da linguagem: declarações, comandos e expressões.
grammar = '''

prog: dec* com+

?com: ID "=" exp -> assign
    | "print" exp -> print
    | "input" ID -> input
    | "if" exp "then" com ("else" com)? -> if_statment
    | "for" ID "=" exp "to" exp "do" com -> for_statment
    | "{" com* "}" -> block

?exp: ID -> var
    | NUM -> num
    | exp "+" exp -> sum
    | exp "-" exp -> sub
    | exp "/" exp -> div
    | exp "*" exp -> mul
    | exp "%" exp -> mod
    | exp "==" exp -> comp

dec: "var" ID ("," ID)*

ID: /[a-zA-Z_][a-zA-Z0-9_]*/
NUM: /[0-9]+/

%import common.WS
%ignore WS
'''
# Estado global usado durante a execução e a validação semântica.
memoria = {}

declaracoes = {}
erros = []

registradores = list(range(32))

# Avaliador: executa a árvore sintática e mantém os valores das variáveis.
def avaliador(tree):
    match tree.data:
        case "prog":
            for com in tree.children:
                avaliador(com)
            return "ok"
        case "dec":
            for token in tree.children:
                memoria.setdefault(str(token), 0)
            return "ok"
        # Avalia literais, variáveis e operações.
        case "num": return int(str(tree.children[0]))
        case "var":
            nome = str(tree.children[0])
            valor = memoria.get(nome)
            if valor is None:
                raise Exception(f"Variavel {nome} nao declarada")
            return valor
        case "comp":
            left = avaliador(tree.children[0])
            right = avaliador(tree.children[1])
            if left == right:
                return 1
            else:
                return 0
        case "sum":
            return avaliador(tree.children[0]) + avaliador(tree.children[1])
        case "sub":
            return avaliador(tree.children[0]) - avaliador(tree.children[1])
        case "div":
            left = avaliador(tree.children[0])
            right = avaliador(tree.children[1])
            if right == 0:
                raise ZeroDivisionError("divisao por zero")
            return left // right
        case "mul":
            return avaliador(tree.children[0]) * avaliador(tree.children[1])
        case "mod":
            left = avaliador(tree.children[0])
            right = avaliador(tree.children[1])
            if right == 0:
                raise ZeroDivisionError("modulo por zero")
            return left % right
        # Executa atribuições, entrada/saída e controle de fluxo.
        case "assign":
            nome = str(tree.children[0])
            valor = avaliador(tree.children[1])
            memoria[nome] = valor
            return "ok"
        case "print":
            valor = avaliador(tree.children[0])
            print(valor)
            return "ok"
        case "input":
            nome = str(tree.children[0])
            # repete o input ate receber um inteiro
            while True:
                entrada = input(f"{nome} (inteiro): ")
                try:
                    valor = int(entrada)
                    break
                except ValueError:
                    print("Entrada inválida: input só recebe tipo __int__")
            memoria[nome] = valor
            return "ok"
        case "block":
            for com in tree.children:
                avaliador(com)
            return "ok"
        case "if_statment":
            condition = tree.children[0]
            c_true = tree.children[1]
            c_false = tree.children[2] if len(tree.children) > 2 else None

            valor = avaliador(condition)
            if valor != 0:
                avaliador(c_true)
            elif c_false is not None:
                avaliador(c_false)
            return "ok"
        case "for_statment":
            iterator = tree.children[0]
            initial_val = avaliador(tree.children[1])
            last_val = avaliador(tree.children[2])
            com = tree.children[3]
            for i in range(initial_val, last_val + 1):
                memoria[iterator] = i
                avaliador(com)
            return "ok"

# Análise semântica: verifica nomes e declarações antes da execução.
def analise_semantica(tree):
    if isinstance(tree, Token):
        return True
    match tree.data:
        case "dec":  # Registra variáveis e detecta declarações repetidas.
            valido = True
            for token in tree.children:
                nome = str(token)
                if nome in declaracoes:
                    erros.append(f"Variavel {nome} declarada mais de uma vez")
                    valido = False
                else:
                    declaracoes[nome] = "int"
            return valido
        case "var":  # Verifica se a variável foi declarada.
            nome = str(tree.children[0])
            if nome not in declaracoes:
                erros.append(f"Variavel {nome} não declarada")
                return False
            return True
        case "num":  # Literais inteiros são válidos semanticamente.
            valor = int(str(tree.children[0]))
            return True
        case "comp":  # Valida os dois operandos da comparação.
            left = analise_semantica(tree.children[0])
            right = analise_semantica(tree.children[1])
            return left and right
        case "sum" | "sub" | "mul" | "div" | "mod":  # Valida expressões aritméticas.
            left = analise_semantica(tree.children[0])
            right = analise_semantica(tree.children[1])
            return left and right
        case "assign":  # Valida a expressão e registra a variável atribuída.
            nome = str(tree.children[0])
            valor = analise_semantica(tree.children[1])

            if not valor:
                return False

            declaracoes[nome] = "int"
            
            return True
        case "input":  # A entrada inicializa uma variável inteira.
            nome = str(tree.children[0])
            declaracoes[nome] = "int"
            return True
        case "if_statment":  # Analisa condição e ramos do condicional.
            exp = analise_semantica(tree.children[0])
            com_if = analise_semantica(tree.children[1]) 
            com_else = analise_semantica(tree.children[2]) if len(tree.children) > 2 else True

            return exp and com_if and com_else
        case "for_statment":  # Valida limites e corpo do laço.
            iterator = str(tree.children[0])
            init_val = analise_semantica(tree.children[1])
            last_val = analise_semantica(tree.children[2])

            declaracoes[iterator] = "int"
            com = analise_semantica(tree.children[3])

            return init_val and last_val and com
        case "block":  # Agrega o resultado dos comandos do bloco.
            resultado = True
            for i in tree.children:
                if not analise_semantica(i):
                    resultado = False
            return resultado  
        case _:
            n_err = 0
            for ch in tree.children:
                if not analise_semantica(ch):
                    n_err += 1
            return n_err == 0

# Gerador de código: converte nós da árvore para instruções da ISA estendida.

def alocar() -> int:
    return registradores.pop(0)

def liberar(r: int):
    registradores.insert(0, r)

ultimo_label = 1
def gerar_assembly(tree):
    global ultimo_label

    match tree.data:
        case "dec":  # Emite espaço inicializado para cada variável.
            for token in tree.children:
                print(f"\t@{str(token)}: 0")
        case "num":  # Carrega uma constante em registrador.
            r = alocar()
            print(f"\tmov r{r}, {str(tree.children[0])}")
            return r
        case "var":  # Carrega o conteúdo de uma variável.
            r = alocar()
            print(f"\tload r{r}, @{str(tree.children[0])}")
            return r
        case "sum":  # Operações binárias reutilizam o registrador esquerdo.
            # Cada subárvore produz um registrador com o valor do operando.
            r1 = gerar_assembly(tree.children[0])
            r2 = gerar_assembly(tree.children[1])
            # Guarda a soma no primeiro registrador e libera o segundo.
            print(f"\tadd r{r1}, r{r1}, r{r2}")
            liberar(r2)
            return r1
        case "sub":
            r1 = gerar_assembly(tree.children[0])
            r2 = gerar_assembly(tree.children[1])
            # Reutiliza o registrador esquerdo para guardar a diferença.
            print(f"\tsub r{r1}, r{r1}, r{r2}")
            liberar(r2)
            return r1
        case "mul":
            r1 = gerar_assembly(tree.children[0])
            r2 = gerar_assembly(tree.children[1])
            # Mantém o resultado no primeiro registrador.
            print(f"\tmult r{r1}, r{r1}, r{r2}")
            liberar(r2)
            return r1
        case "div":
            r1 = gerar_assembly(tree.children[0])
            r2 = gerar_assembly(tree.children[1])
            # A divisão usa os dois operandos e sobrescreve o primeiro.
            print(f"\tdiv r{r1}, r{r1}, r{r2}")
            liberar(r2)
            return r1
        case "mod":
            r1 = gerar_assembly(tree.children[0])
            r2 = gerar_assembly(tree.children[1])
            # Calcula o resto e libera o registrador do divisor.
            print(f"\tmod r{r1}, r{r1}, r{r2}")
            liberar(r2)
            return r1
        case "comp":
            r1 = gerar_assembly(tree.children[0])
            r2 = gerar_assembly(tree.children[1])
            # seq escreve 1 se os operandos forem iguais e 0 caso contrário.
            print(f"\tseq r{r1}, r{r1}, r{r2}")
            liberar(r2)
            return r1
        case "assign":  # Armazena o resultado da expressão na variável.
            nome = str(tree.children[0])
            # A expressão retorna o registrador que contém seu resultado.
            r = gerar_assembly(tree.children[1])
            print(f"\tstore r{r}, @{nome}")
            # O valor já foi salvo, então o registrador pode ser reutilizado.
            liberar(r)
        case "print":  # Envia o valor calculado à saída.
            r = gerar_assembly(tree.children[0])
            print(f"\tprint r{r}")
            liberar(r)
        case "input":
            # tirado do Linux x86-64, não cairá na prova, espero...
            nome = str(tree.children[0])
            r = alocar()
            print(f"\tmov rax, 0\t; syscall read")
            print(f"\tmov rdi, 0\t; stdin")
            print(f"\tmov r{r}, {nome}\t; mov ao registrador")
            print(f"\tmov rdx, 100\t; tamanho do buffer fictício (100 bytes)")
            print(f"\tsyscall")
            liberar(r)
        case "if_statment":  # Gera saltos e rótulos para os ramos.
            # Usa um rótulo próprio para cada if, inclusive os aninhados.
            label = ultimo_label
            ultimo_label += 1

            # A condição e o ramo else são opcionais conforme a árvore/gramática.
            test = tree.children[0]
            c_true = tree.children[1]
            c_false = tree.children[2] if len(tree.children) > 2 else None
            r = gerar_assembly(test)

            # Se não houver else, o salto falso vai direto ao fim do if.
            label_false = f"%else{label}" if c_false is not None else f"%fimSe{label}"
            print(f"\tjumpZ r{r} {label_false}")
            liberar(r)

            # Emite o ramo verdadeiro e, se existir, o ramo alternativo.
            gerar_assembly(c_true)
            if c_false is not None:
                print(f"\tjump %fimSe{label}")
                print(f"\t%else{label}")
                gerar_assembly(c_false)

            print(f"%fimSe{label}")
        case "for_statment":  # Gera teste do limite, corpo, incremento e retorno.
            # Cria rótulos exclusivos e obtém as partes do nó do laço.
            label = ultimo_label
            ultimo_label += 1

            iterator = tree.children[0]
            init_val = tree.children[1]
            last_val = tree.children[2]
            command = tree.children[3]

            # Inicializa a variável de iteração e calcula o limite uma vez.
            r_init = gerar_assembly(init_val)
            print(f"\tstore r{r_init}, @{iterator}")
            liberar(r_init)

            r_limit = gerar_assembly(last_val)

            # No início de cada volta, sai quando i ultrapassa o limite inclusivo.
            print(f"%inicioFor{label}")

            r_i = alocar()
            r_cond = alocar()

            print(f"\tload r{r_i}, @{iterator}")
            print(f"\tsgt r{r_cond}, r{r_i}, r{r_limit}")
            print(f"\tjumpNZ r{r_cond} %fimFor{label}")

            # Emite o corpo antes do incremento do contador.
            gerar_assembly(command)

            # Incrementa i e salta de volta ao teste.
            r_one = alocar()
            print(f"\tmov r{r_one}, 1")
            print(f"\tadd r{r_i}, r{r_i}, r{r_one}")
            print(f"\tstore r{r_i}, @{iterator}")

            print(f"\tjump %inicioFor{label}")

            print(f"%fimFor{label}")
            # Devolve todos os temporários usados pelo laço ao alocador.
            liberar(r_one)
            liberar(r_cond)
            liberar(r_i)
            liberar(r_limit)
        case "block":
            # Emite os comandos do bloco na ordem em que aparecem.
            for ch in tree.children:
                gerar_assembly(ch)
        case "prog":  # Emite primeiro o código e depois os dados.
            # Reinicia registradores e rótulos para uma nova compilação.
            registradores[:] = range(32)
            ultimo_label = 1
            print("code: ")
            print("_main: ")
            # Declarações ficam separadas do fluxo de instruções.
            for ch in tree.children:
                if ch.data != "dec":
                    gerar_assembly(ch)
            print("\n\ndata:")
            for ch in tree.children:
                if ch.data == "dec":
                    gerar_assembly(ch)




# Interpretador: valida o programa e só então o executa.
def interpretador(cod, parser):
    declaracoes.clear()
    memoria.clear()
    erros.clear()

    # Constrói a árvore sintática a partir do código-fonte.
    tree = parser.parse(cod)
    result = analise_semantica(tree)
    if not result:
        # Mostra os diagnósticos e interrompe a execução se houver erros.
        print("Erros semanticos encontrados: ")
        for e in erros:
            print(f"{e}\n")
        return False
    # Executa somente depois da análise semântica bem-sucedida.
    print("Nenhum erro detectado, iniciando avaliação/execução")
    avaliador(tree)
    return True

# Programa principal: lê cada arquivo de teste e o envia ao interpretador.
def main():
    # Cria um parser e processa os arquivos de teste em ordem.
    parser = Lark(grammar, parser="lalr", start="prog")
    test_dir = Path(__file__).parent / "test"

    for arquivo in sorted(test_dir.glob("*.lang")):
        print(f"\n--- Executando {arquivo.name} ---")
        codigo = arquivo.read_text(encoding="utf-8")
        interpretador(codigo, parser)


if __name__=='__main__':
    main()
