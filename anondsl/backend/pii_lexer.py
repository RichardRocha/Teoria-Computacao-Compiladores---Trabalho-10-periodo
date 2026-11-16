import ply.lex as lex


class PIILexer:
    tokens = ('CPF', 'EMAIL', 'TELEFONE', 'CEP', 'DATA', 'PALAVRA', 'PONTUACAO')

    t_CPF = r'\b\d{3}\.\d{3}\.\d{3}\-\d{2}\b|\b\d{11}\b'
    t_EMAIL = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
    t_TELEFONE = r'\(?\d{2}\)?\s?\d{4,5}\-\d{4}'
    t_CEP = r'\b\d{5}\-\d{3}\b'
    t_DATA = r'\b\d{2}\/\d{2}\/\d{4}\b'
    t_PONTUACAO = r'[.,!?;:()"]'
    t_PALAVRA = r'[^\s.,!?;:()"]+'

    t_ignore = ' \t\r'

    def t_newline(self, t):
        r'\n+'
        t.lexer.lineno += len(t.value)

    def t_error(self, t):
        print(f"[Erro Léxico PII] Caractere inválido '{t.value[0]}' na linha {t.lineno}")
        t.lexer.skip(1)

    def __init__(self):
        self.lexer = lex.lex(module=self)

    def tokenize(self, text):
        self.lexer.lineno = 1
        self.lexer.input(text)
        return [
            {'type': tok.type, 'value': tok.value, 'lexpos': tok.lexpos, 'lineno': tok.lineno}
            for tok in self.lexer
        ]