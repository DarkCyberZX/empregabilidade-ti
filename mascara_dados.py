"""Dados pessoais (e-mail, telefone, WhatsApp e CPF) trocados por marcadores, em todas as fontes."""
import re

_NUM11 = re.compile(r"(?<!\d)\d{11}(?!\d)")
_CPF = re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}\s?-\s?\d{2}(?!\d)")
_WHATS = re.compile(r"(?:https?://)?(?:www\.|api\.|chat\.)?(?:wa\.me|whatsapp\.com)/[^\s\"'<>]*", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# telefone: DDD entre parênteses; DDD separado ou junto de celular (9 + 8 dígitos); ou fixo com hífen
_FONE = re.compile(r"(?<![\d/.,])(?:\+?55[\s.-]?)?(?:"
                   r"\(\s?0?[1-9][1-9]\s?\)[\s.-]{0,3}(?:9[\s.]?)?\d{4}[\s.-]{0,3}\d{4}"
                   r"|0?[1-9][1-9][\s.-]{0,3}9[\s.]?\d{4}[\s.-]?\d{4}"
                   r"|0?[1-9][1-9][\s.]{0,2}[2-5]\d{3}-\d{4})(?![\d/])")


def cpf_valido(s: str) -> bool:
    """Onze dígitos cujos dois últimos conferem com o cálculo do CPF."""
    if len(set(s)) == 1:
        return False
    n = [int(c) for c in s]
    return all(sum(n[i] * (k + 1 - i) for i in range(k)) * 10 % 11 % 10 == n[k] for k in (9, 10))


def mascara(txt):
    if not isinstance(txt, str):
        return txt
    if "@" in txt:
        txt = _EMAIL.sub("[e-mail]", txt)
    if "wa.me" in txt.lower() or "whatsapp.com" in txt.lower():
        txt = _WHATS.sub("[whatsapp]", txt)
    txt = _CPF.sub("[cpf]", txt)
    txt = _NUM11.sub(lambda m: "[cpf]" if cpf_valido(m[0]) else m[0], txt)
    return _FONE.sub("[telefone]", txt)
