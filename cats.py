"""Content categories of DA_TextMaster, keyed by Id digit-length + prefix."""
def cat(i):
    s = str(i); n = len(s)
    if n == 12 and s[:2] == '90': return 'creditos'
    if n == 4 and s == '2000': return 'licenca'
    if n == 5 and s[0] == '1': return 'casos'  # deduções, falas de reação e cena antiga (não é só demo)
    if n == 7 and s[0] == '9': return 'enigmas'
    if n == 11: return 'historia'
    if n == 12 or (n == 9 and s[:2] in ('21', '22', '28')): return 'npc'
    return 'interface'
