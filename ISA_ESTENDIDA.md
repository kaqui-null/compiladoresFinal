# ISA Estendida — Referência Concisa

## Arquitetura

Máquina virtual RISC do tipo **Load/Store**: operações aritméticas, lógicas e comparações usam registradores; a memória é acessada por `load` e `store`.

- 32 registradores de 32 bits: `$r0`–`$r29` de uso geral, `$r30`/`$sp` para pilha e `$r31`/`$ra` para endereço de retorno.
- `$pc` é o contador de instruções, interno à máquina.
- Cada instrução ocupa 32 bits (4 bytes).

## Formatos de instrução

| Formato | Campos |
|---|---|
| R | opcode 6 bits, `Rd` 5, `Rs1` 5, `Rs2` 5, reservado 11 |
| I | opcode 6 bits, registrador 5, imediato/endereço 21 |
| J | opcode 6 bits, destino 26 |
| S | opcode 6 bits, reservado 26 |

## Instruções

`Rd` é destino; `Rs`, `Rs1` e `Rs2` são fontes. Comparações retornam `1` (verdadeiro) ou `0` (falso).

### Movimentação e memória

| Instrução | Formato | Opcode | Efeito |
|---|---:|---:|---|
| `mov Rd, imm` | I | `0x01` | `Rd ← imm` |
| `load Rd, @var` | I | `0x02` | `Rd ← Mem[@var]` |
| `store Rs, @var` | I | `0x03` | `Mem[@var] ← Rs` |
| `push Rs` | I | `0x04` | `sp ← sp−4`; `Mem[sp] ← Rs` |
| `pop Rd` | I | `0x05` | `Rd ← Mem[sp]`; `sp ← sp+4` |

### Aritmética e lógica

| Instrução | Formato | Opcode | Efeito |
|---|---:|---:|---|
| `add Rd, Rs1, Rs2` | R | `0x10` | soma |
| `sub Rd, Rs1, Rs2` | R | `0x11` | subtração |
| `mult Rd, Rs1, Rs2` | R | `0x12` | multiplicação |
| `div Rd, Rs1, Rs2` | R | `0x13` | divisão inteira arredondada para baixo |
| `mod Rd, Rs1, Rs2` | R | `0x14` | resto da divisão |
| `neg Rd, Rs1` | R | `0x15` | inversão de sinal |
| `and Rd, Rs1, Rs2` | R | `0x16` | AND |
| `or Rd, Rs1, Rs2` | R | `0x17` | OR |
| `not Rd, Rs1` | R | `0x18` | complemento/NOT |
| `xor Rd, Rs1, Rs2` | R | `0x19` | XOR |

### Comparação

| Instrução | Opcode | Resultado em `Rd` |
|---|---:|---|
| `seq Rd, Rs1, Rs2` | `0x1A` | `Rs1 == Rs2` |
| `sne Rd, Rs1, Rs2` | `0x1B` | `Rs1 != Rs2` |
| `slt Rd, Rs1, Rs2` | `0x1C` | `Rs1 < Rs2` |
| `sle Rd, Rs1, Rs2` | `0x1D` | `Rs1 <= Rs2` |
| `sgt Rd, Rs1, Rs2` | `0x1E` | `Rs1 > Rs2` |
| `sge Rd, Rs1, Rs2` | `0x1F` | `Rs1 >= Rs2` |

Todas são instruções de formato R.

### Desvios e sub-rotinas

| Instrução | Formato | Opcode | Efeito |
|---|---:|---:|---|
| `jump Label` | J | `0x20` | salto incondicional |
| `jumpZ Rs, Label` | I | `0x21` | salta se `Rs == 0` |
| `jumpNZ Rs, Label` | I | `0x22` | salta se `Rs != 0` |
| `call Label` | J | `0x23` | `ra ← pc+4`; salta para `Label` |
| `ret` | S | `0x24` | `pc ← ra` |

## Exemplo

Código-fonte compatível com a gramática do projeto:

```text
var x, y, res
if x == y then {
    res = x + y
} else {
    res = 0
}
```

Assembly ilustrativo:

```asm
code:
_main:
    load r0, @x
    load r1, @y
    seq r2, r0, r1
    jumpZ r2, else1
    add r3, r0, r1
    store r3, @res
    jump fim1
else1:
    mov r3, 0
    store r3, @res
fim1:

data:
@x:   defint 0
@y:   defint 0
@res: defint 0
```

Os opcodes acima são os valores especificados para esta ISA. Endereços de variáveis e rótulos são resolvidos pelo montador; formatos como `@var` e `defint` representam a notação assembly adotada neste documento.
