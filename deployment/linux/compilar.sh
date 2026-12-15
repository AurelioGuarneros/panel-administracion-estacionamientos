#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

# Compilar y probar dentro de la distribución de destino, sobre CPU nativa.
. /etc/os-release
arquitectura=$(dpkg --print-architecture)
case "$ID:$VERSION_ID:$arquitectura" in
    ubuntu:24.04:amd64) plataforma=ubuntu24.04; python_abi=3.12; python_siguiente=3.13 ;;
    debian:13:arm64) plataforma=trixie; python_abi=3.13; python_siguiente=3.14 ;;
    *) echo "Entorno de compilación incompatible: $ID $VERSION_ID $arquitectura" >&2; exit 1 ;;
esac
version=2026.12.15.6
paquete=panel-estacionamientos
nombre="${paquete}_${version}+${plataforma}_${arquitectura}"
temporal=$(mktemp -d)
trap 'rm -rf "$temporal"' EXIT
python3 -m venv "$temporal/venv"
python="$temporal/venv/bin/python"
"$python" -m pip install -r deployment/windows/requirements-build.txt
"$python" -m pip check
timeout -k 10 180 xvfb-run -a "$python" deployment/windows/pruebas.py
timeout -k 10 90 env PYTHONPATH=. "$python" deployment/linux/prueba_pdf.py
"$python" -m PyInstaller --noconfirm --clean deployment/windows/panel.spec

raiz="$temporal/deb"
destino="$raiz/opt/$paquete"
mkdir -p "$destino" "$raiz/DEBIAN" "$raiz/usr/bin"
cp -a dist/PanelEstacionamientos/. "$destino/"
/usr/bin/python3 deployment/linux/compilar_recuperacion.py "$raiz"
install -m755 deployment/linux/panel-estacionamientos-recuperacion "$raiz/usr/bin/"
install -m755 deployment/linux/panel-configurar-correo "$raiz/usr/bin/"
install -Dm644 deployment/linux/panel-configurar-correo.desktop "$raiz/usr/share/applications/panel-configurar-correo.desktop"

no_distribuibles=$(find "$raiz" \( -name .git -o -name '*.py' -o -name '*.pyw' -o -name '*.sqlite*' -o -name '*.sql' -o -name recuperacion.json -o -name '*_settings.json' -o -name database_connection_configuration.json \) -print)
if [[ -n "$no_distribuibles" ]]; then
    printf 'Archivos no distribuibles:\n%s\n' "$no_distribuibles" >&2
    exit 1
fi
ln -s "/opt/$paquete/PanelEstacionamientos" "$raiz/usr/bin/$paquete"
install -Dm644 "deployment/linux/$paquete.desktop" "$raiz/usr/share/applications/$paquete.desktop"
mkdir -p "$raiz/usr/share/pixmaps"
"$python" -c 'from PIL import Image; import sys; Image.open(sys.argv[1]).save(sys.argv[2])' \
    Public/Images/logo_pase.jpg "$raiz/usr/share/pixmaps/$paquete.png"
cat > "$raiz/DEBIAN/control" <<CONTROL
Package: $paquete
Version: $version+$plataforma
Architecture: $arquitectura
Maintainer: Panel de Estacionamientos
Section: office
Priority: optional
Depends: libc6, libx11-6, ca-certificates, python3 (>= $python_abi), python3 (<< $python_siguiente), python3-pymysql, mariadb-client, sudo, socat, mariadb-server, libreoffice-calc
Description: Panel de administración de estacionamientos
 Consultas, reportes y administración de estacionamientos.
CONTROL
artefactos=dist/instaladores
mkdir -p "$artefactos"
dpkg-deb --root-owner-group --build "$raiz" "$artefactos/$nombre.deb"
"$python" -m pip freeze > "$artefactos/dependencias-$arquitectura.txt"
printf 'Commit: %s\nSistema: %s\nArquitectura: %s\n' "${GITHUB_SHA:-local}" "$PRETTY_NAME" "$arquitectura" > "$artefactos/compilacion-$arquitectura.txt"
(cd "$artefactos" && sha256sum "$nombre.deb" > "SHA256SUMS-$arquitectura.txt")

if [[ "${1:-}" == --verificar ]]; then
    bash deployment/linux/verificar.sh "$python"
fi
