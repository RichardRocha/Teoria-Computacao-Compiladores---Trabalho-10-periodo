# AnonDSL — Linguagem de Domínio Específico para Anonimização de Dados Pessoais

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![PLY](https://img.shields.io/badge/Parser-PLY%20(Lex%2FYacc)-green)
![Compliance](https://img.shields.io/badge/Compliance-LGPD%20%2F%20GDPR-orange)
![Status](https://img.shields.io/badge/Status-Concluído-brightgreen)

Compilador completo e Máquina Virtual baseada em pilha (**`AnonVM`**) desenvolvidos para a especificação declarativa, validação semântica e execução automatizada de políticas de anonimização de Informações de Identificação Pessoal (**PII** — *Personally Identifiable Information*) em conformidade com a **Lei Geral de Proteção de Dados (LGPD)**.

Projeto prático desenvolvido para a disciplina de **Teoria da Computação e Compiladores** (10º Período — Engenharia de Computação, Fundação Hermínio Ometto — FHO).

### Autores
* **Richard Nicholas Rocha** - **RA: 113760**
* **Arlyson Silva** - **RA: 113627**
* **Kauan Vitor Torres de Melo** - **RA: 113471**

---

## Sumário
1. [Visão Geral e Arquitetura](#1-visão-geral-e-arquitetura)
2. [Estrutura de Diretórios](#2-estrutura-de-diretórios)
3. [Instalação e Execução](#3-instalação-e-execução)
4. [Manual da Linguagem (AnonDSL)](#4-manual-da-linguagem-anondsl)
   - [Gramática Formal (EBNF)](#41-gramática-formal-ebnf)
   - [Entidades, Níveis de Risco e Ações](#42-entidades-níveis-de-risco-e-ações)
   - [Regras Semânticas e Conformidade LGPD](#43-regras-semânticas-e-conformidade-lgpd)
   - [Exemplo de Política Declarativa](#44-exemplo-de-política-declarativa)
5. [Código Intermediário (RPN) e Máquina Virtual (AnonVM)](#5-código-intermediário-rpn-e-máquina-virtual-anonvm)
6. [Testes e Visualização de Resultados](#6-testes-e-visualização-de-resultados)

---

## 1. Visão Geral e Arquitetura

A implementação de regras de mascaramento e privacidade diretamente em linguagens de propósito geral (Python, Java, C++) gera alto acoplamento e dificulta a auditoria por Oficiais de Proteção de Dados (DPOs). A **AnonDSL** resolve esse problema separando a **declaração da política** do **motor de execução**:

```text
+--------------------+     +----------------------------------------+     +--------------------+
| politica.anondsl   | --> |       FRONT-END (AnonDSLCompiler)      | --> |   Bytecode RPN     |
| (Código Declarativo|     |  1. Análise Léxica (ply.lex)           |     |   + Tabela de      |
|  de Privacidade)   |     |  2. Análise Sintática LALR(1) (yacc)   |     |     Símbolos       |
+--------------------+     |  3. Análise Semântica (Regras LGPD)    |     +---------+----------+
                           +----------------------------------------+               |
                                                                                    v
+--------------------+     +----------------------------------------+     +--------------------+
| Texto Anonimizado  | <-- |        BACK-END (AnonVM + PIILexer)    | <-- | Fluxo de Entrada   |
| + Relatório HTML   |     |  • Varredura Regex de PII (DFAs)       |     | (teste.txt)        |
+--------------------+     |  • Máquina Virtual Baseada em Pilha    |     +--------------------+
                           +----------------------------------------+
```

### Etapas de Tradução Implementadas
1. **Análise Léxica e Sintática (`AnonDSLCompiler`):** Tokenização e validação estrutural ascendente $LALR(1)$ via biblioteca `PLY`.
2. **Análise Semântica e Tabela de Símbolos:** Registro de metadados de cada entidade e bloqueio preventivo de políticas inválidas ou inseguras (`SemanticError`).
3. **Geração de Código Intermediário:** Síntese pós-fixada em **Notação Polonesa Reversa (RPN)** com emissão automática de rótulos (`L0:`, `L1:`) e instruções de controle de fluxo (`JF`, `JUMP`).
4. **Execução em Máquina Virtual (`AnonVM`):** Processamento linear do *bytecode* utilizando Contador de Programa (`PC`) e Pilha de Avaliação (`eval_stack`), preservando deslocamentos originais (`lexpos`) do texto de entrada.

---

## 2. Estrutura de Diretórios

```text
projeto10semestre/
├── main.py                              # Orquestrador principal, execução e bateria de testes
├── .gitignore                           # Exclusão de .venv, caches e arquivos temporários
├── README.md                            # Documentação técnica e manual do usuário
│
├── anondsl/                             # Pacote principal do compilador e da VM
│   ├── __init__.py
│   ├── exceptions.py                    # Exceção personalizada SemanticError
│   │
│   ├── frontend/                        # Camada 1: Compilação da DSL
│   │   ├── __init__.py
│   │   └── compiler.py                  # Léxico DSL, Sintático, Semântico e Emissor RPN
│   │
│   ├── backend/                         # Camada 2: Reconhecimento PII e Execução
│   │   ├── __init__.py
│   │   ├── pii_lexer.py                 # Analisador léxico de dados sensíveis via Regex
│   │   └── vm.py                        # Máquina Virtual baseada em pilha (AnonVM)
│   │
│   └── reporting/                       # Camada 3: Auditoria visual
│       ├── __init__.py
│       └── report.py                    # Gerador do painel HTML de rastreamento da pilha
│
├── examples/                            # Arquivos de exemplo para execução
│   ├── politica.anondsl                 # Política declarativa válida (LGPD_Protecao)
│   └── teste.txt                        # Documento de texto livre contendo PII
│
├── simulator/                           # Ferramenta didática interativa
│   └── simulador_anondsl_ast_vm.html    # Simulador visual passo a passo (AST -> RPN -> VM)
│
└── output/                              # Diretório gerado em tempo de execução
    └── relatorio_execucao_anondsl.html  # Relatório detalhado do bytecode e trace da VM
```

---

## 3. Instalação e Execução

### Pré-requisitos
* **Python 3.10** ou superior
* **pip** (gerenciador de pacotes Python)

### Passo a Passo

1. **Clonar o repositório:**
   ```bash
   git clone [https://github.com/RichardRocha/Teoria-Computacao-Compiladores---Trabalho-10-periodo.git](https://github.com/RichardRocha/Teoria-Computacao-Compiladores---Trabalho-10-periodo.git)
   cd Teoria-Computacao-Compiladores---Trabalho-10-periodo
   ```

2. **Criar e ativar o ambiente virtual:**
   * **Windows (Git Bash):**
     ```bash
     python -m venv .venv
     source .venv/Scripts/activate
     ```
   * **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   * **Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instalar a dependência (`ply`):**
   ```bash
   pip install ply
   ```

4. **Executar o pipeline completo:**
   ```bash
   python main.py
   ```

5. **Visualizar os artefatos gráficos:**
   * **Relatório real da execução:** Abra `output/relatorio_execucao_anondsl.html` no navegador após rodar `main.py` para inspecionar as 33 instruções RPN, a Tabela de Símbolos atualizada e os passos da pilha.
   * **Simulador interativo:** Abra `simulator/simulador_anondsl_ast_vm.html` diretamente no navegador para acompanhar a travessia pós-ordem da AST e a execução instrução por instrução na VM.

---

## 4. Manual da Linguagem (AnonDSL)

### 4.1. Gramática Formal (EBNF)

```ebnf
<policy_spec>   ::= "policy" <ID> "{" <entity_list> "}"
<entity_list>   ::= <entity_decl> | <entity_decl> <entity_list>
<entity_decl>   ::= "entity" <ID> "{" <property_list> "}"
<property_list> ::= <property> | <property> <property_list>
<property>      ::= "risk" ":" <risk_level> ";"
                  | "action" ":" <action_type> ";"
<risk_level>    ::= "critical" | "high" | "medium" | "low"
<action_type>   ::= "suppress" | "generalize" | "keep"
```

### 4.2. Entidades, Níveis de Risco e Ações

| Categoria | Valores Permitidos | Descrição / Comportamento na VM |
| :--- | :--- | :--- |
| **Entidades (`entity`)** | `CPF`, `EMAIL`, `TELEFONE`, `CEP`, `DATA` | Tipos de dados sensíveis mapeados pelo `PIILexer`. |
| **Níveis de Risco (`risk`)** | `critical`, `high`, `medium`, `low` | Classificação de sensibilidade regulatória do dado. |
| **Ações (`action`)** | `suppress` | Oculta integralmente o dado (ex.: `555.456.789-00` $\rightarrow$ `[CPF_SUPPRESSED]`). |
| | `generalize` | Aplica mascaramento parcial mantendo o contexto (ex.: `pedro@email.com` $\rightarrow$ `p***@email.com`; `13655-000` $\rightarrow$ `13655-***`). |
| | `keep` | Preserva o valor original inalterado no texto de saída. |

### 4.3. Regras Semânticas e Conformidade LGPD

Antes de emitir qualquer instrução de *bytecode*, o analisador semântico valida quatro restrições obrigatórias:
1. **Unicidade de Entidades:** Uma mesma entidade não pode ser declarada duas vezes na mesma política.
2. **Domínio Fechado:** Apenas entidades pertencentes ao conjunto `{CPF, EMAIL, TELEFONE, CEP, DATA}` são aceitas.
3. **Completude de Propriedades:** Toda entidade deve possuir exatamente um atributo `risk` e um atributo `action` (sem omissões ou duplicidades).
4. **Conformidade LGPD (`critical` $\times$ `keep`):** É estritamente proibido atribuir `action: keep` a uma entidade classificada com `risk: critical`. Caso ocorra, a compilação é abortada com `SemanticError`.

### 4.4. Exemplo de Política Declarativa

Arquivo `examples/politica.anondsl`:

```text
policy LGPD_Protecao {
    entity CPF {
        risk: critical;
        action: suppress;
    }
    entity EMAIL {
        risk: high;
        action: generalize;
    }
    entity TELEFONE {
        risk: low;
        action: keep;
    }
    entity CEP {
        risk: medium;
        action: generalize;
    }
    entity DATA {
        risk: medium;
        action: generalize;
    }
}
```

---

## 5. Código Intermediário (RPN) e Máquina Virtual (AnonVM)

O compilador traduz a AST validada em um vetor linear de instruções em **Notação Polonesa Reversa (RPN)** executado pela `AnonVM`:

| Instrução | Operandos na Pilha | Operação Executada na `AnonVM` |
| :--- | :--- | :--- |
| `INIT_POLICY` | `[nome_politica]` | Inicializa o contexto de execução da política. |
| `BIND_RULE` | `[entidade, risco, acao]` | Desempilha os três argumentos e vincula a regra à entidade na VM. |
| `LOAD_STREAM` | — | Aciona o `PIILexer` para tokenizar o texto de entrada. |
| `HAS_TOKEN` | — | Empilha `True` se houver tokens pendentes no fluxo, ou `False` caso contrário. |
| `JF <label>` | `[condicao]` | Desempilha o topo; se `False`, desvia o `PC` para o rótulo `<label>`. |
| `FETCH_TOKEN` | — | Lê o próximo token do fluxo e o empilha na `eval_stack`. |
| `APPLY_RULE` | `[token]` | Aplica a regra (`suppress`, `generalize` ou `keep`), atualiza a Tabela de Símbolos e grava a saída. |
| `JUMP <label>` | — | Desvio incondicional do `PC` para `<label>`. |
| `HALT` | — | Encerra a execução da Máquina Virtual. |

---

## 6. Testes e Visualização de Resultados

Ao executar `python main.py`, o sistema realiza automaticamente:

1. **Compilação e Execução Positiva:**
   * **Entrada (`examples/teste.txt`):**
     > *"Pedro mora em Limeira, na Rua das Flores, 123. CEP 13655-000. Seu CPF é 555.456.789-00. Seu telefone é (19) 99999-8888. Seu email é pedro@email.com."*
   * **Saída Anonimizada (`AnonVM`):**
     > *"Pedro mora em Limeira, na Rua das Flores, 123. CEP 13655-\*\*\*. Seu CPF é [CPF_SUPPRESSED]. Seu telefone é (19) 99999-8888. Seu email é p\*\*\*@email.com."*

2. **Bateria de Testes Negativos (Validação de Erros):**
   * **Teste Semântico 1 (Violação LGPD):** Bloqueia `entity CPF { risk: critical; action: keep; }` com `SemanticError`.
   * **Teste Semântico 2 (Entidade Duplicada):** Bloqueia a redeclaração de `EMAIL` na mesma política com `SemanticError`.
   * **Teste Sintático:** Intercepta a ausência de ponto e vírgula (`;`) indicando linha, coluna e token inesperado (`SyntaxError`).