"""Recuperación con correo ficticio y con el MariaDB del EXE instalado."""
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / 'tests'), str(RAIZ / 'deployment/linux')]

from Models.mariadb_windows import conectar, directorio
from prueba_recuperacion import BASE, CORREO, NOMBRE, probar
from Tools.configurar_recuperacion_windows import configurar, leer, ruta
from Tools.entorno_windows import datos_usuario


def preparar():
    catalogo = datos_usuario() / 'estado-prueba-catalogo.json'
    catalogo.write_text(json.dumps({'settings': [
        {'id': BASE, 'database': BASE, 'email': CORREO, 'name_config': NOMBRE}
    ]}), encoding='utf-8')
    perfil = configurar(imap={'host': 'correo.example.invalid', 'usuario': 'prueba@example.invalid',
                              'password': 'solo-prueba-ficticia', 'carpeta': 'INBOX', 'puerto': 993},
                         catalogo=catalogo)
    assert b'solo-prueba-ficticia' not in ruta().read_bytes()
    probar(perfil, datos_usuario() / 'prueba-primer-respaldo', 1)
    probar(perfil, datos_usuario() / 'prueba-segundo-respaldo', 2)
    assert len(list((directorio() / 'resguardos').glob('*.sql'))) == 1


def verificar_persistencia():
    assert leer()['imap']['password'] == 'solo-prueba-ficticia'
    with conectar('lector', database=BASE) as cn, cn.cursor() as c:
        c.execute('SELECT COUNT(*) FROM Entradas')
        assert c.fetchone() == (2,)


if __name__ == '__main__':
    # El código de producción resuelve los binarios dentro del paquete instalado.
    import Models.mariadb_windows as motor
    instalado = Path(sys.argv[1])
    motor.recursos = lambda: instalado / '_internal'
    if sys.argv[2] == 'preparar':
        preparar()
    else:
        verificar_persistencia()
