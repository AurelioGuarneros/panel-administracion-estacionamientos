"""Verificadores de contraseñas para cuentas locales nuevas."""
from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes

PREFIJO = '$pbkdf2-sha256$'
ITERACIONES = 600_000


def proteger(password):
    sal = token_bytes(16)
    resumen = pbkdf2_hmac('sha256', password.encode('utf-8'), sal, ITERACIONES)
    return f'{PREFIJO}{sal.hex()}${resumen.hex()}'


def partes(verificador):
    sal, resumen = verificador.removeprefix(PREFIJO).split('$')
    if len(sal) != 32 or len(resumen) != 64:
        raise ValueError('Verificador inválido.')
    sal, resumen = bytes.fromhex(sal), bytes.fromhex(resumen)
    if len(sal) != 16 or len(resumen) != 32:
        raise ValueError('Verificador inválido.')
    return sal, resumen


def coincide(password, verificador):
    try:
        sal, esperado = partes(verificador)
    except ValueError:
        return False
    actual = pbkdf2_hmac('sha256', password.encode('utf-8'), sal, ITERACIONES)
    return compare_digest(actual, esperado)
