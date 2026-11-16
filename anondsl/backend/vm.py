from anondsl.backend.pii_lexer import PIILexer


class AnonVM:
    def __init__(self):
        self.pii_lexer = PIILexer()

    def _transform_value(self, token_type, value, action):
        if action == 'suppress':
            return f"[{token_type}_SUPPRESSED]"
        elif action == 'generalize':
            if token_type == 'CPF':
                digits = ''.join(filter(str.isdigit, value))
                return f"{digits[:3]}.***.***-**" if len(digits) == 11 else "***.***.***-**"
            elif token_type == 'EMAIL':
                parts = value.split('@')
                return f"{parts[0][0]}***@{parts[1]}"
            elif token_type == 'TELEFONE':
                return value[:4] + ' *****-****' if value.startswith('(') else '** *****-****'
            elif token_type == 'CEP':
                return value[:5] + '-***'
            elif token_type == 'DATA':
                parts = value.split('/')
                return f"**/**/{parts[2]}" if len(parts) == 3 else "**/**/****"
            return "[GENERALIZED]"
        return value

    def _map_labels(self, program):
        return {
            instr[:-1]: i
            for i, instr in enumerate(program)
            if isinstance(instr, str) and instr.endswith(':')
        }

    def execute(self, bytecode, symbol_table, input_text):
        eval_stack = []
        trace_log = []
        labels = self._map_labels(bytecode)
        pc = 0

        policy_name = ""
        active_rules = {}
        tokens_stream = []
        token_idx = 0
        last_pos = 0
        output_chunks = []

        while pc < len(bytecode):
            instr = bytecode[pc]
            action_desc = ""

            if isinstance(instr, str) and instr.endswith(':'):
                action_desc = f"Label {instr[:-1]} detectado"

            elif instr == 'INIT_POLICY':
                policy_name = eval_stack.pop()
                action_desc = f"Política '{policy_name}' inicializada na VM"

            elif instr == 'BIND_RULE':
                action = eval_stack.pop()
                risk = eval_stack.pop()
                entity = eval_stack.pop()
                active_rules[entity] = {'risk': risk, 'action': action}
                symbol_table[entity]['status'] = 'ATIVA_NA_VM'
                action_desc = f"Regra vinculada: {entity} -> (risk={risk}, action={action})"

            elif instr == 'LOAD_STREAM':
                tokens_stream = self.pii_lexer.tokenize(input_text)
                token_idx = 0
                last_pos = 0
                output_chunks = []
                action_desc = f"Fluxo léxico carregado: {len(tokens_stream)} tokens identificados"

            elif instr == 'HAS_TOKEN':
                has_more = 1 if token_idx < len(tokens_stream) else 0
                eval_stack.append(has_more)
                action_desc = f"Verifica fim do fluxo ({token_idx}/{len(tokens_stream)}) -> Empilha {has_more}"

            elif instr == 'FETCH_TOKEN':
                tok = tokens_stream[token_idx]
                token_idx += 1
                eval_stack.append(tok)
                action_desc = f"Token lido: ({tok['type']}, '{tok['value']}')"

            elif instr == 'APPLY_RULE':
                tok = eval_stack.pop()
                output_chunks.append(input_text[last_pos:tok['lexpos']])

                if tok['type'] in active_rules:
                    rule_action = active_rules[tok['type']]['action']
                    transformed = self._transform_value(tok['type'], tok['value'], rule_action)
                    output_chunks.append(transformed)
                    symbol_table[tok['type']]['ocorrencias'] += 1
                    action_desc = f"PII [{tok['type']}] -> {rule_action.upper()} ('{tok['value']}' => '{transformed}')"
                else:
                    output_chunks.append(tok['value'])
                    action_desc = f"Token comum [{tok['type']}] mantido ('{tok['value']}')"

                last_pos = tok['lexpos'] + len(tok['value'])

            elif instr == 'JF':
                target_label = bytecode[pc + 1]
                cond = eval_stack.pop()
                stack_repr = [f"<{x['type']}:{x['value']}>" if isinstance(x, dict) else x for x in eval_stack]
                if cond == 0:
                    trace_log.append((pc, f"JF {target_label}", stack_repr, f"Condição Falsa -> Salto para {target_label}"))
                    pc = labels[target_label]
                    continue
                trace_log.append((pc, f"JF {target_label}", stack_repr, "Condição Verdadeira -> Continua"))
                pc += 2
                continue

            elif instr == 'JUMP':
                target_label = bytecode[pc + 1]
                stack_repr = [f"<{x['type']}:{x['value']}>" if isinstance(x, dict) else x for x in eval_stack]
                trace_log.append((pc, f"JUMP {target_label}", stack_repr, f"Salto incondicional para {target_label}"))
                pc = labels[target_label]
                continue

            elif instr == 'HALT':
                output_chunks.append(input_text[last_pos:])
                stack_repr = [f"<{x['type']}:{x['value']}>" if isinstance(x, dict) else x for x in eval_stack]
                trace_log.append((pc, instr, stack_repr, "Execução encerrada (HALT). Texto reconstruído."))
                break

            else:
                eval_stack.append(instr)
                action_desc = f"Push operando '{instr}'"

            stack_repr = [f"<{x['type']}:{x['value']}>" if isinstance(x, dict) else x for x in eval_stack]
            trace_log.append((pc, instr, stack_repr, action_desc))
            pc += 1

        return "".join(output_chunks), trace_log