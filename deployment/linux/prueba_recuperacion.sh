#!/usr/bin/env bash
# Se ejecuta exclusivamente dentro del contenedor desechable de CI.
set -euo pipefail
python=$1
salida=$2
usuario=panelci
unset XDG_DATA_HOME
trap 'echo "Fallo en prueba de recuperación, línea $LINENO" >&2' ERR
useradd --create-home --shell /bin/bash "$usuario"
home=/home/$usuario
umask 022
temporal=$(mktemp -d)
servidor=
trap 'if [[ -n "$servidor" ]]; then kill "$servidor" 2>/dev/null || true; wait "$servidor" || true; fi; rm -rf "$temporal"' EXIT
chmod 0755 "$temporal"
install -d -o mysql -g mysql "$temporal/mariadb"
socket="$temporal/mariadb/panel.sock"
mariadb-install-db --no-defaults --user=mysql --datadir="$temporal/mariadb" --skip-test-db > "$temporal/init.log" 2>&1 ||
    { cat "$temporal/init.log"; exit 1; }
/usr/sbin/mariadbd --no-defaults --user=mysql --datadir="$temporal/mariadb" --socket="$socket" \
    --pid-file="$temporal/mariadb/pid" --skip-networking --lower-case-table-names=0 > "$temporal/server.log" 2>&1 &
servidor=$!
for intento in {1..25}; do
    if mariadb-admin --no-defaults --socket="$socket" ping --silent 2>/dev/null; then break; fi
    sleep 1
done
mariadb-admin --no-defaults --socket="$socket" ping --silent || { cat "$temporal/server.log"; exit 1; }

install -d -m700 -o "$usuario" -g "$usuario" "$home/.config" "$home/.config/panel-estacionamientos"
perfil="$home/.config/panel-estacionamientos/recuperacion.json"
catalogo="$home/.local/share/panel-estacionamientos/datos/Config/config_files"
install -d -o "$usuario" -g "$usuario" "$catalogo"
archivo="$catalogo/database_connection_configuration.json"
echo '{"settings":[{"id":"demo","name_config":"PV ficticio","database":"db_PUNTO_SANTA_ROSA_PV","email":"origen@example.invalid","activo":true}]}' > "$archivo"
printf 'correo.example.invalid\n993\nprueba@example.invalid\nficticia\nINBOX\n%s\n' "$socket" |
    runuser -u "$usuario" -- panel-configurar-correo
test "$(stat -c %a "$perfil")" = 600
cp "$perfil" "$temporal/perfil.json"
usuarios="$catalogo/user_settings.json"
echo '{"usuario":"demo","password":"prueba-ficticia"}' > "$usuarios"
sha256sum "$archivo" "$perfil" "$usuarios" > "$temporal/privados"
panel-estacionamientos-recuperacion preparar --usuario "$usuario" --perfil "$perfil"
panel-estacionamientos-recuperacion preparar --usuario "$usuario" --perfil "$perfil" --instalar
# Una segunda preparación conserva las mismas autorizaciones y contraseñas.
panel-estacionamientos-recuperacion preparar --usuario "$usuario" --perfil "$perfil" --instalar
cmp "$perfil" "$temporal/perfil.json"
visudo -cf /etc/sudoers.d/panel-estacionamientos
runuser -u "$usuario" -- /usr/bin/sudo -n -l -- /usr/local/sbin/panel-activar-seguro   db_PUNTO_SANTA_ROSA_PV 0000000000000000000000000000000000000000000000000000000000000000
chmod 0755 "$(dirname "$python")/../.."
test -x /usr/local/sbin/panel-activar-seguro
timeout --kill-after=10s 120s runuser -u "$usuario" -- "$python" deployment/linux/prueba_recuperacion.py > "$salida"
test "$(find /var/backups/panel-estacionamientos -name '*.sql' -size +0c | wc -l)" -eq 1
# Probar el paquete anterior y la actualización con una base activa.
dpkg --remove panel-estacionamientos
dpkg -i anterior/*.deb
comprobar() {
    sha256sum -c "$temporal/privados"
    test "$(mariadb --no-defaults --socket="$socket" -NBe 'SELECT COUNT(*) FROM db_PUNTO_SANTA_ROSA_PV.Entradas')" = 2
    runuser -u "$usuario" -- "$python" -c 'from Models.configuracion_respaldos import leer_perfil, conectar_local; c=conectar_local(leer_perfil(), "lector", database="db_PUNTO_SANTA_ROSA_PV"); assert c.open; c.close()'
}
comprobar
dpkg -i dist/instaladores/*.deb
comprobar
runuser -u "$usuario" -- panel-estacionamientos-recuperacion perfil > /dev/null
echo 'Actualización desde 2026.12.10.1 con catálogo, credenciales y dos filas conservadas' >> "$salida"
