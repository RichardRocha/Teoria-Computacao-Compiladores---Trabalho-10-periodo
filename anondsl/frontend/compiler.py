import ply.lex as lex
import ply.yacc as yacc
from anondsl.exceptions import SemanticError

class AnonDSLCompiler:
    tokens = (
        'POLICY', 'ENTITY', 'RISK', 'ACTION',
        'RISK_LEVEL', 'ACTION_TYPE', 'IDENTIFIER',
        'LBRACE', 'RBRACE', 'COLON', 'SEMICOLON'
    )

    reserved = {
        'policy': 'POLICY',
        'entity': 'ENTITY',
        'risk': 'RISK',
        'action': 'ACTION'
    }

    t_LBRACE = r'\{'
    t_RBRACE = r'\}'
    t_COLON = r':'
    t_SEMICOLON = r';'
    t_ignore = ' \t\r'

    def t_newline(self, t):
        r'\n+'
        t.lexer.lineno += len(t.value)

    def t_RISK_LEVEL(self, t):
        r'critical|high|medium|low'
        return t

    def t_ACTION_TYPE(self, t):
        r'suppress|generalize|keep'
        return t

    def t_IDENTIFIER(self, t):
        r'[a-zA-Z_][a-zA-Z0-9_]*'
        t.type = self.reserved.get(t.value, 'IDENTIFIER')
        return t

    def t_error(self, t):
        raise SyntaxError(f"Erro Léxico na política (linha {t.lineno}): caractere inválido '{t.value[0]}'")

    # -----------------------------------------------------------------
    # REGRAS GRAMATICAIS (YACC) + SÍNTESE DE BYTECODE RPN
    # -----------------------------------------------------------------
    def p_policy_root(self, p):
        'policy_spec : POLICY IDENTIFIER LBRACE entity_list RBRACE'
        policy_name = p[2]
        entities_rpn = p[4]

        lbl_loop = self.vm_get_next_label()
        lbl_end = self.vm_get_next_label()

        p[0] = (
            [policy_name, 'INIT_POLICY'] +
            entities_rpn +
            ['LOAD_STREAM'] +
            [f'{lbl_loop}:', 'HAS_TOKEN', 'JF', lbl_end, 'FETCH_TOKEN', 'APPLY_RULE', 'JUMP', lbl_loop, f'{lbl_end}:', 'HALT']
        )

    def p_entity_list(self, p):
        '''entity_list : entity_decl
                       | entity_decl entity_list'''
        p[0] = p[1] if len(p) == 2 else p[1] + p[2]

    def p_entity_decl(self, p):
        'entity_decl : ENTITY IDENTIFIER LBRACE property_list RBRACE'
        entity_name = p[2]
        props = p[4]

        self.sa_insert_symbol(entity_name, props)
        p[0] = [entity_name, props['risk'], props['action'], 'BIND_RULE']

    def p_property_list(self, p):
        '''property_list : property
                         | property property_list'''
        if len(p) == 2:
            p[0] = p[1]
        else:
            for k in p[2]:
                if k in p[1]:
                    raise SemanticError(f"Erro Semântico: Propriedade '{k}' duplicada na mesma entidade.")
            p[0] = {**p[1], **p[2]}

    def p_property_risk(self, p):
        'property : RISK COLON RISK_LEVEL SEMICOLON'
        p[0] = {'risk': p[3]}

    def p_property_action(self, p):
        'property : ACTION COLON ACTION_TYPE SEMICOLON'
        p[0] = {'action': p[3]}

    def p_error(self, p):
        if p:
            raise SyntaxError(f"Erro Sintático na linha {p.lineno} (coluna {p.lexpos}): token inesperado '{p.value}' ({p.type})")
        raise SyntaxError("Erro Sintático: Fim de arquivo inesperado (verifique chaves '}' faltantes).")

    # -----------------------------------------------------------------
    # TABELA DE SÍMBOLOS E VALIDAÇÃO SEMÂNTICA
    # -----------------------------------------------------------------
    def sa_insert_symbol(self, entity_name, props):
        valid_entities = {'CPF', 'EMAIL', 'TELEFONE', 'CEP', 'DATA'}
        valid_risks = {'critical', 'high', 'medium', 'low'}
        valid_actions = {'suppress', 'generalize', 'keep'}

        if entity_name in self.tabela_simbolos:
            raise SemanticError(f"{entity_name} : Entidade previamente declarada na política.")

        if entity_name not in valid_entities:
            raise SemanticError(f"{entity_name} : Entidade desconhecida. Permitidas: {sorted(valid_entities)}")

        if 'risk' not in props or 'action' not in props:
            raise SemanticError(f"{entity_name} : Atributos 'risk' e 'action' são obrigatórios.")

        risk, action = props['risk'], props['action']

        if risk not in valid_risks or action not in valid_actions:
            raise SemanticError(f"{entity_name} : Valores inválidos (risk={risk}, action={action}).")

        if risk == 'critical' and action == 'keep':
            raise SemanticError(
                f"{entity_name} : Violação de conformidade LGPD — entidade de risco 'critical' não pode utilizar a ação 'keep'."
            )

        self.tabela_simbolos[entity_name] = {
            'risk': risk,
            'action': action,
            'ocorrencias': 0,
            'status': 'COMPILADA'
        }
        self.log_semantico.append(('DECLARAÇÃO', entity_name, risk, action, 'Validada e inserida na Tabela de Símbolos'))

    def vm_get_next_label(self):
        label = f'L{self._label_counter}'
        self._label_counter += 1
        return label

    def __init__(self):
        self.tabela_simbolos = {}
        self.log_semantico = []
        self._label_counter = 0
        self.lexer = lex.lex(module=self)
        self.parser = yacc.yacc(module=self, write_tables=False, debug=False)

    def compile(self, policy_code):
        self.tabela_simbolos.clear()
        self.log_semantico.clear()
        self._label_counter = 0
        self.lexer.lineno = 1
        bytecode = self.parser.parse(policy_code, lexer=self.lexer)
        return bytecode, self.tabela_simbolos