#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

artefactos="$PWD/dist/instaladores"
arquitectura=$(dpkg --print-architecture)
(cd anterior && sha256sum -c "SHA256SUMS-$arquitectura.txt")
paquete=panel-estacionamientos
deb=("$artefactos"/"${paquete}_"*"_$arquitectura.deb")
test "${#deb[@]}" -eq 1
test "$(dpkg-deb -f "${deb[0]}" Architecture)" = "$arquitectura"

temporal=$(mktemp -d)
trap 'rm -rf "$temporal"' EXIT
export XDG_DATA_HOME="$temporal/datos"
datos="$XDG_DATA_HOME/$paquete/datos"
dpkg -i "${deb[0]}"
test -f "/usr/share/applications/$paquete.desktop"
if ! timeout --kill-after=10s 180s xvfb-run -a -e /dev/stderr "/usr/bin/$paquete" --smoke-test "$artefactos/prueba-$arquitectura.json"; then
    if [[ -f "$datos/logs/errores.log" ]]; then
        cat "$datos/logs/errores.log" >&2
    fi
    exit 1
fi
# El informe ficticio se genera con umask privado dentro del contenedor.
chmod 0644 "$artefactos/prueba-$arquitectura.json"
mkdir -p "$datos/Config/config_files"
printf 'configuracion ficticia\n' > "$datos/Config/config_files/user_settings.json"
printf 'datos ficticios\n' > "$datos/testigo.sqlite3"
sha256sum "$datos/Config/config_files/user_settings.json" "$datos/testigo.sqlite3" > "$temporal/testigos"
dpkg -i "${deb[0]}"
sha256sum --check "$temporal/testigos"
dpkg --remove "$paquete"
sha256sum --check "$temporal/testigos"
dpkg -i "${deb[0]}"
sha256sum --check "$temporal/testigos"
printf 'Instalación, acceso directo, ejecución gráfica, reinstalación y conservación de datos: OK\n' > "$artefactos/instalacion-$arquitectura.txt"

if [[ $# -eq 1 ]]; then
    timeout --kill-after=10s 200s bash deployment/linux/prueba_recuperacion.sh "$1" "$artefactos/recuperacion-$arquitectura.txt"
fi
