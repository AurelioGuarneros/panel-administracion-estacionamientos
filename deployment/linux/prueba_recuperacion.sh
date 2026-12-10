#!/usr/bin/env bash
# Se ejecuta exclusivamente dentro del contenedor desechable de CI.
set -euo pipefail
python=$1
salida=$2
usuario=panelci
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
cat > "$temporal/perfil.json" <<JSON
{"version":1,"imap":{"host":"correo.example.invalid","puerto":993,"usuario":"prueba@example.invalid","password":"ficticia","carpeta":"INBOX"},
 "mariadb":{"socket":"$socket","lector":{"user":"panel_lect_0123456789ab","password":"ficticia"},
 "importador":{"user":"panel_imp_0123456789ab","password":"ficticia"}},
 "estaciones":[{"id":"demo","name_config":"PV ficticio","database":"db_PUNTO_SANTA_ROSA_PV","email":"origen@example.invalid","activo":true}]}
JSON
install -m600 -o "$usuario" -g "$usuario" "$temporal/perfil.json" "$perfil"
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
