import os
from anondsl.frontend.compiler import AnonDSLCompiler
from anondsl.backend.vm import AnonVM
from anondsl.reporting.report import gerar_relatorio_html
from anondsl.exceptions import SemanticError


def carregar_arquivo(caminho, fallback):
    if os.path.exists(caminho):
        with open(caminho, 'r', encoding='utf-8') as f:
            return f.read()
    return fallback


if __name__ == '__main__':
    os.makedirs('output', exist_ok=True)

    policy_fallback = """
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
    """

    text_fallback = (
        "Pedro mora em Limeira, na Rua das Flores, 123. CEP 13655-000. "
        "Seu CPF é 555.456.789-00. Seu telefone é (19) 99999-8888. "
        "Seu email é pedro@email.com."
    )

    policy_code = carregar_arquivo('examples/politica.anondsl', policy_fallback)
    sample_text = carregar_arquivo('examples/teste.txt', text_fallback)

    # 1. Front-end: Análise Léxica, Sintática, Semântica e Geração de Bytecode RPN
    compiler = AnonDSLCompiler()
    bytecode, tabela_simbolos = compiler.compile(policy_code)

    print("=== 1. BYTECODE RPN GERADO ===")
    print(bytecode)

    # 2. Back-end: Execução na Máquina Virtual de Pilha (AnonVM)
    vm = AnonVM()
    anonymized_text, trace_log = vm.execute(bytecode, tabela_simbolos, sample_text)

    print("\n=== 2. TABELA DE SÍMBOLOS FINAL ===")
    for ent, dados in tabela_simbolos.items():
        print(f"  {ent}: {dados}")

    print("\n=== 3. TEXTO ORIGINAL ===")
    print(sample_text)

    print("\n=== 4. TEXTO ANONIMIZADO (SAÍDA DA VM) ===")
    print(anonymized_text)

    # 3. Relatório Visual HTML
    caminho_relatorio = 'output/relatorio_execucao_anondsl.html'
    gerar_relatorio_html(
        bytecode,
        tabela_simbolos,
        trace_log,
        sample_text,
        anonymized_text,
        output_file=caminho_relatorio
    )
    print(f"\n[OK] Relatório visual salvo em '{caminho_relatorio}'.")

    # 4. Bateria de Testes Negativos (Validação Semântica e Sintática)
    print("\n=== 5. TESTES DE VALIDAÇÃO DO COMPILADOR ===")

    # Teste A: Violação de conformidade LGPD (risco critical + ação keep)
    try:
        compiler.compile("""
        policy PoliticaInvalidaLGPD {
            entity CPF {
                risk: critical;
                action: keep;
            }
        }
        """)
    except SemanticError as e:
        print(f"[Teste Semântico 1 - OK]: {e}")

    # Teste B: Entidade duplicada na mesma política
    try:
        compiler.compile("""
        policy PoliticaDuplicada {
            entity EMAIL { risk: high; action: generalize; }
            entity EMAIL { risk: low; action: keep; }
        }
        """)
    except SemanticError as e:
        print(f"[Teste Semântico 2 - OK]: {e}")

    # Teste C: Erro sintático (ponto e vírgula ausente)
    try:
        compiler.compile("""
        policy PoliticaErroSintatico {
            entity CEP {
                risk: medium
                action: generalize;
            }
        }
        """)
    except SyntaxError as e:
        print(f"[Teste Sintático - OK]: {e}")