"""Utilidades para trabajar con RUT chilenos."""


def limpiar_rut(rut_bruto):
    """Quita puntos, guiones y espacios y pasa la K a mayúscula (ej: 12.345.678-5 -> 123456785)."""
    return str(rut_bruto).replace(".", "").replace("-", "").strip().upper()


def validar_rut(rut_bruto):
    """Valida un RUT con el algoritmo Módulo 11. Devuelve True si es válido."""
    rut_limpio = limpiar_rut(rut_bruto)
    if len(rut_limpio) < 8:
        return False

    cuerpo = rut_limpio[:-1]
    dv_ingresado = rut_limpio[-1]

    if not cuerpo.isdigit():
        return False

    suma = 0
    multiplo = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplo
        multiplo = multiplo + 1 if multiplo < 7 else 2

    dv_esperado = 11 - (suma % 11)
    if dv_esperado == 11:
        dv_calculado = '0'
    elif dv_esperado == 10:
        dv_calculado = 'K'
    else:
        dv_calculado = str(dv_esperado)

    return dv_calculado == dv_ingresado
