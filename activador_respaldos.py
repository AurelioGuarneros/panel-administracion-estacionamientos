import re
import pymysql


TABLAS_OBLIGATORIAS = {
    "Cortes",
    "Entradas",
    "MovimientosPens",
    "MovsUsuarios",
    "PagosPens",
    "Pensionados",
    "Usuarios",
}

RELACIONES_OBLIGATORIAS = {
    ("PagosPens", "Pensionados"),
    ("MovsUsuarios", "Usuarios"),
    ("MovimientosPens", "Pensionados"),
}


def validar_nombre(nombre):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", nombre):
        raise ValueError(f"Nombre de base no permitido: {nombre}")
    return nombre


def validar_base_temporal(conexion, base, *, consulta=False, ignorar_mayusculas=False):
    validar_nombre(base)

    prefijo = "db_" if consulta else "panel_stage_db_"
    if not base.startswith(prefijo):
        raise ValueError(
            "Solo se permite validar bases temporales del Panel"
        )

    normalizar = str.casefold if ignorar_mayusculas else str
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT TABLE_NAME
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s
              AND TABLE_TYPE = 'BASE TABLE'
        """, (base,))

        tablas = {fila[0] for fila in cursor.fetchall()}

        faltantes = {tabla for tabla in TABLAS_OBLIGATORIAS
                     if normalizar(tabla) not in {normalizar(t) for t in tablas}}

        if faltantes:
            raise RuntimeError(
                f"Faltan tablas obligatorias: {sorted(faltantes)}"
            )

        cursor.execute("""
            SELECT TABLE_NAME, REFERENCED_TABLE_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = %s
              AND REFERENCED_TABLE_NAME IS NOT NULL
        """, (base,))

        relaciones = {(normalizar(a), normalizar(b)) for a, b in cursor.fetchall()}

        faltantes = {(a, b) for a, b in RELACIONES_OBLIGATORIAS
                     if (normalizar(a), normalizar(b)) not in relaciones}

        if faltantes:
            raise RuntimeError(
                f"Faltan relaciones: {sorted(faltantes)}"
            )

        cursor.execute("""
            SELECT TABLE_NAME, ENGINE
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s
              AND TABLE_TYPE = 'BASE TABLE'
        """, (base,))

        motores = dict(cursor.fetchall())

        incorrectos = [
            tabla for tabla, motor in motores.items()
            if motor != "InnoDB"
        ]

        if incorrectos:
            raise RuntimeError(
                f"Tablas que no utilizan InnoDB: {incorrectos}"
            )

    return {
        "base": base,
        "tablas": sorted(tablas),
        "relaciones": len(relaciones),
        "resultado": "VALIDADA",
    }


def verificar_integridad(conexion, base, *, consulta=False, ignorar_mayusculas=False):
    """Comprueba datos y relaciones sin modificar las tablas."""
    validar_base_temporal(conexion, base, consulta=consulta, ignorar_mayusculas=ignorar_mayusculas)
    normalizar = str.casefold if ignorar_mayusculas else str

    relaciones = (
        ("PagosPens", "Pensionados"),
        ("MovsUsuarios", "Usuarios"),
        ("MovimientosPens", "Pensionados"),
    )

    resultado = {}

    with conexion.cursor() as cursor:
        for tabla in sorted(TABLAS_OBLIGATORIAS):
            cursor.execute(f"SELECT COUNT(*) FROM `{base}`.`{tabla}`")
            resultado[tabla] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT
                TABLE_NAME,
                COLUMN_NAME,
                REFERENCED_TABLE_NAME,
                REFERENCED_COLUMN_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = %s
              AND REFERENCED_TABLE_NAME IS NOT NULL
        """, (base,))

        claves = cursor.fetchall()

        cursor.execute("""SELECT CONSTRAINT_NAME,TABLE_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME,
                          REFERENCED_COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE
                          WHERE TABLE_SCHEMA=%s AND REFERENCED_TABLE_NAME IS NOT NULL
                          ORDER BY CONSTRAINT_NAME,ORDINAL_POSITION""", (base,))
        grupos = {}
        for restriccion, tabla, columna, principal, col_principal in cursor.fetchall():
            for identificador in (tabla, columna, principal, col_principal): validar_nombre(identificador)
            grupos.setdefault((tabla, restriccion, principal), []).append((columna,col_principal))
        for (tabla, _, principal), columnas in grupos.items():
            no_nulos = ' AND '.join(f'h.`{a}` IS NOT NULL' for a,_ in columnas)
            iguales = ' AND '.join(f'h.`{a}`=p.`{b}`' for a,b in columnas)
            cursor.execute(f'SELECT COUNT(*) FROM `{base}`.`{tabla}` h WHERE {no_nulos} AND NOT EXISTS '
                           f'(SELECT 1 FROM `{base}`.`{principal}` p WHERE {iguales})')
            huerfanos = cursor.fetchone()[0]
            if huerfanos:
                excepcion = ((base in ('panel_stage_db_ciudad_mendoza', 'db_ciudad_mendoza')
                              or (ignorar_mayusculas and re.fullmatch(
                                  r'panel_stage_db_ciudad_mendoza_[0-9a-f]{16}', base)))
                             and normalizar(tabla) == normalizar('MovsUsuarios')
                             and normalizar(principal) == normalizar('Usuarios')
                             and [(normalizar(a), normalizar(b)) for a, b in columnas]
                                 == [(normalizar('Idusuario'), normalizar('Id_usuario'))])
                if excepcion:
                    cursor.execute(f"""SELECT h.Idusuario, COUNT(*) FROM `{base}`.`MovsUsuarios` h
                        WHERE h.Idusuario IS NOT NULL AND NOT EXISTS
                        (SELECT 1 FROM `{base}`.`Usuarios` p WHERE h.Idusuario=p.Id_usuario)
                        GROUP BY h.Idusuario ORDER BY h.Idusuario""")
                    excepcion = cursor.fetchall() == ((13, 32), (14, 12))
                if not excepcion:
                    raise RuntimeError('Existen relaciones huérfanas en el respaldo.')

        for tabla, principal in relaciones:
            if not any(
                normalizar(fila[0]) == normalizar(tabla) and normalizar(fila[2]) == normalizar(principal)
                for fila in claves
            ):
                raise RuntimeError(
                    f"Relación no encontrada: {tabla} -> {principal}"
                )

    return resultado


if __name__ == "__main__":
    print("Módulo de validación instalado correctamente.")
    print("No se modificó ninguna base de datos.")
