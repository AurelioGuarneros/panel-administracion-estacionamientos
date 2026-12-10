#!/usr/bin/env bash
# Solo en la distribución de CI recién instalada. No se incorpora a los paquetes.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y "$1" mariadb-server
printf '[mariadbd]\nskip-networking\n' > /etc/mysql/mariadb.conf.d/90-panel-socket.cnf
service mariadb restart
mariadb-admin ping --silent
useradd --create-home --shell /bin/bash panelci
install -d -o panelci -g panelci -m700 /home/panelci/.config /home/panelci/.config/panel-estacionamientos
perfil=/home/panelci/.config/panel-estacionamientos/recuperacion.json
umask 077
cat > "$perfil" <<'JSON'
{"version":1,"imap":{"host":"correo.example.invalid","puerto":993,"usuario":"prueba@example.invalid","password":"ficticia","carpeta":"INBOX"},
 "mariadb":{"socket":"/run/mysqld/mysqld.sock","lector":{"user":"panel_lect_0123456789ab","password":"ficticia"},
 "importador":{"user":"panel_imp_0123456789ab","password":"ficticia"}},
 "estaciones":[{"id":"demo","name_config":"PV ficticio","database":"db_PUNTO_SANTA_ROSA_PV","email":"origen@example.invalid","activo":true}]}
JSON
chown panelci:panelci "$perfil"
panel-estacionamientos-recuperacion preparar --usuario panelci --perfil "$perfil" --instalar
# Se aplica solo a la distribución desechable del runner.
printf '[boot]\nsystemd=true\n[user]\ndefault=panelci\n' > /etc/wsl.conf
chmod 0644 /etc/wsl.conf
