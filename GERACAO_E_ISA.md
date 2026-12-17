# Geração de Assembly: testes e ISA

Este documento reúne os cinco programas de `test/`, o assembly produzido atualmente por `gerar_assembly()` e a referência da ISA estendida. O assembly é uma saída textual do gerador; não foi montado nem executado em uma máquina virtual da ISA.

## ISA existente

A arquitetura é uma máquina virtual RISC do tipo **Load/Store**. Operações aritméticas, lógicas e comparações usam registradores; `load` e `store` acessam memória.

- 32 registradores de 32 bits: `$r0`–`$r29` de propósito geral, `$r30`/`$sp` para pilha e `$r31`/`$ra` para endereço de retorno; `$pc` é interno.
- Instruções têm 32 bits (4 bytes).
- Formatos: **R** (registradores), **I** (imediato/memória/desvio condicional), **J** (salto/chamada) e **S** (controle sem operandos).
- Nas operações, `Rd` é o destino e `Rs1`/`Rs2` são operandos. Comparações gravam `1` para verdadeiro ou `0` para falso.

### Instruções e opcodes

| Grupo | Instrução | Formato | Opcode | Operação |
|---|---|---:|---:|---|
| Memória | `mov Rd, imm` | I | `0x01` | Carrega constante |
| Memória | `load Rd, @var` | I | `0x02` | Lê `Mem[@var]` |
| Memória | `store Rs, @var` | I | `0x03` | Grava em `Mem[@var]` |
| Pilha | `push Rs` | I | `0x04` | Empilha registrador |
| Pilha | `pop Rd` | I | `0x05` | Desempilha para registrador |
| Aritmética | `add Rd, Rs1, Rs2` | R | `0x10` | Soma |
| Aritmética | `sub Rd, Rs1, Rs2` | R | `0x11` | Subtração |
| Aritmética | `mult Rd, Rs1, Rs2` | R | `0x12` | Multiplicação |
| Aritmética | `div Rd, Rs1, Rs2` | R | `0x13` | Divisão inteira |
| Aritmética | `mod Rd, Rs1, Rs2` | R | `0x14` | Resto da divisão |
| Aritmética | `neg Rd, Rs1` | R | `0x15` | Inverte sinal |
| Lógica | `and Rd, Rs1, Rs2` | R | `0x16` | AND |
| Lógica | `or Rd, Rs1, Rs2` | R | `0x17` | OR |
| Lógica | `not Rd, Rs1` | R | `0x18` | NOT/complemento |
| Lógica | `xor Rd, Rs1, Rs2` | R | `0x19` | XOR |
| Comparação | `seq Rd, Rs1, Rs2` | R | `0x1A` | Igual |
| Comparação | `sne Rd, Rs1, Rs2` | R | `0x1B` | Diferente |
| Comparação | `slt Rd, Rs1, Rs2` | R | `0x1C` | Menor |
| Comparação | `sle Rd, Rs1, Rs2` | R | `0x1D` | Menor ou igual |
| Comparação | `sgt Rd, Rs1, Rs2` | R | `0x1E` | Maior |
| Comparação | `sge Rd, Rs1, Rs2` | R | `0x1F` | Maior ou igual |
| Controle | `jump Label` | J | `0x20` | Salto incondicional |
| Controle | `jumpZ Rs, Label` | I | `0x21` | Salta se zero |
| Controle | `jumpNZ Rs, Label` | I | `0x22` | Salta se diferente de zero |
| Função | `call Label` | J | `0x23` | Chama sub-rotina e salva retorno em `ra` |
| Função | `ret` | S | `0x24` | Retorna por `ra` |

## Convenções usadas pelo gerador

- `r0`, `r1`, ... são registradores temporários. O gerador aloca-os para expressões e reutiliza-os depois.
- `@nome` representa uma variável na memória.
- `code:` e `_main:` marcam a seção de instruções e o ponto de entrada.
- `data:` contém as variáveis declaradas, inicializadas com `0`.
- Rótulos `%inicioForN`, `%fimForN`, `%elseN` e `%fimSeN` marcam destinos de salto.
- O `for` gerado percorre de início até limite **inclusivo**, incrementando de um em um.

> **Atenção à compatibilidade:** os opcodes pertencem à especificação da ISA, mas a saída de `main.py` ainda é assembly textual e não foi validada por um montador. O formato de dados `@var: 0` difere do exemplo `@var: defint 0`; confirme a sintaxe aceita pelo montador. O código de `input` emite instruções de syscall de Linux x86-64, que não fazem parte do conjunto de instruções tabelado da máquina virtual.

---

## Teste 01 — Aritmética

### Código-fonte

```text
var total, difference, ratio, remainder
total = 12 + 3 * 4
difference = total - 5
ratio = difference / 2
remainder = total % 5
print total
print ratio + remainder
```

### Assembly gerado

```asm
code:
_main:
    mov r0, 12
    mov r1, 3
    mov r2, 4
    mult r1, r1, r2
    add r0, r0, r1
    store r0, @total
    load r0, @total
    mov r1, 5
    sub r0, r0, r1
    store r0, @difference
    load r0, @difference
    mov r1, 2
    div r0, r0, r1
    store r0, @ratio
    load r0, @total
    mov r1, 5
    mod r0, r0, r1
    store r0, @remainder
    load r0, @total
    print r0
    load r0, @ratio
    load r1, @remainder
    add r0, r0, r1
    print r0

data:
    @total: 0
    @difference: 0
    @ratio: 0
    @remainder: 0
```

**Como ler:** cada expressão é calculada em registradores; `store` grava o resultado na variável. `load` recupera valores antes de novas operações. `mult`, `div` e `mod` correspondem à multiplicação, divisão inteira e resto. `print` envia o valor do registrador à saída.

## Teste 02 — Entrada e saída

### Código-fonte

```text
var name, age
input name
input age
print name
print age + 1
```

### Assembly gerado

```asm
code:
_main:
    mov rax, 0      ; syscall read
    mov rdi, 0      ; stdin
    mov r0, name    ; mov ao registrador
    mov rdx, 100    ; tamanho do buffer fictício (100 bytes)
    syscall
    mov rax, 0      ; syscall read
    mov rdi, 0      ; stdin
    mov r0, age     ; mov ao registrador
    mov rdx, 100    ; tamanho do buffer fictício (100 bytes)
    syscall
    load r0, @name
    print r0
    load r0, @age
    mov r1, 1
    add r0, r0, r1
    print r0

data:
    @name: 0
    @age: 0
```

**Como ler:** o código lê as variáveis e depois imprime `name` e `age + 1`. Porém, os `syscall` emitidos são específicos de Linux x86-64 e não instruções desta ISA virtual. Além disso, a variável `name` é tratada pelo avaliador como entrada inteira; a nomenclatura não implica suporte a texto.

## Teste 03 — Condicional

### Código-fonte

```text
var score
score = 8
if score then {
    print score
} else {
    print 0
}
```

### Assembly gerado

```asm
code:
_main:
    mov r0, 8
    store r0, @score
    load r0, @score
    jumpZ r0 %else1
    load r0, @score
    print r0
    jump %fimSe1
    %else1
    mov r0, 0
    print r0
%fimSe1

data:
    @score: 0
```

**Como ler:** a condição é carregada em `r0`. `jumpZ` salta para `%else1` se ela for zero; caso contrário, executa o ramo verdadeiro e pula o `else` até `%fimSe1`.

## Teste 04 — Laço `for`

### Código-fonte

```text
var i
for i = 1 to 5 do {
    print i
}
```

### Assembly gerado

```asm
code:
_main:
    mov r0, 1
    store r0, @i
    mov r0, 5
%inicioFor1
    load r1, @i
    sgt r2, r1, r0
    jumpNZ r2 %fimFor1
    load r3, @i
    print r3
    mov r3, 1
    add r1, r1, r3
    store r1, @i
    jump %inicioFor1
%fimFor1

data:
    @i: 0
```

**Como ler:** inicializa `i` com 1 e carrega o limite 5. No início de cada iteração, `sgt` testa se `i > 5`; se verdadeiro, `jumpNZ` encerra o laço. Caso contrário, executa o corpo, incrementa `i` e volta ao rótulo inicial.

## Teste 05 — Controle aninhado

### Código-fonte

```text
var n, i, value
input n
for i = 1 to n do {
    if i == 2 then {
        value = i * 2 + n % 3
        print value
    } else {
        print 0
    }
}
```

### Assembly gerado

```asm
code:
_main:
    mov rax, 0      ; syscall read
    mov rdi, 0      ; stdin
    mov r0, n       ; mov ao registrador
    mov rdx, 100    ; tamanho do buffer fictício (100 bytes)
    syscall
    mov r0, 1
    store r0, @i
    load r0, @n
%inicioFor1
    load r1, @i
    sgt r2, r1, r0
    jumpNZ r2 %fimFor1
    load r3, @i
    mov r4, 2
    seq r3, r3, r4
    jumpZ r3 %else2
    load r3, @i
    mov r4, 2
    load r5, @n
    mov r6, 3
    mod r5, r5, r6
    add r4, r4, r5
    mult r3, r3, r4
    store r3, @value
    load r3, @value
    print r3
    jump %fimSe2
    %else2
    mov r3, 0
    print r3
%fimSe2
    mov r3, 1
    add r1, r1, r3
    store r1, @i
    jump %inicioFor1
%fimFor1

data:
    @n: 0
    @i: 0
    @value: 0
```

**Como ler:** o laço percorre `i` de 1 até `n`. `seq` testa `i == 2`; o resultado controla o `if`. No ramo verdadeiro, o código calcula `i * 2 + n % 3`, armazena em `value` e imprime. No outro ramo, imprime zero.

## Observações sobre os resultados

- Os testes foram usados para validar parsing e geração textual; a saída não foi executada por uma VM da ISA.
- A gramática trata atualmente os operadores aritméticos no mesmo nível de precedência. Assim, a árvore produzida para `12 + 3 * 4` pode não corresponder à precedência matemática convencional; o assembly acima documenta a saída efetiva atual do gerador.
- O nome de cada opcode deve corresponder exatamente ao montador da disciplina. A especificação usa `mult`, enquanto dados, rótulos e syscalls ainda precisam ser compatibilizados com a implementação concreta da VM/montador.
