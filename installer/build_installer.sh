#!/bin/sh
# Gera o instalador .exe a partir dos arquivos do mod instalados em ~mods.
# Uso: ./build_installer.sh [versao]   (padrão 0.9-beta)
set -e
cd "$(dirname "$0")"
VER=${1:-0.9-beta}
MODS="../_build/out"  # saída do build.sh (funciona com o jogo aberto)
CSC=/c/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe
mkdir -p build ../release
python -c "
import gzip,shutil,sys
for f in ['zzz_PTBR_P.pak','zzz_PTBR_P.ucas','zzz_PTBR_P.utoc']:
    with open(sys.argv[1]+'/'+f,'rb') as i, gzip.open('build/'+f+'.gz','wb',9) as o: shutil.copyfileobj(i,o)
" "$MODS"
build() { # $1 nível de execução, $2 saída
  sed "s/LEVEL/$1/" app.manifest > build/app.manifest
  "$CSC" -nologo -target:winexe -codepage:65001 -optimize -win32manifest:build/app.manifest -out:"$2" \
    -r:System.Windows.Forms.dll -r:System.Drawing.dll \
    -resource:build/zzz_PTBR_P.pak.gz,zzz_PTBR_P.pak.gz \
    -resource:build/zzz_PTBR_P.ucas.gz,zzz_PTBR_P.ucas.gz \
    -resource:build/zzz_PTBR_P.utoc.gz,zzz_PTBR_P.utoc.gz \
    Instalador.cs
}
build requireAdministrator "../release/Instalar_Traducao_Professor_Layton_NWS_v$VER.exe"
build asInvoker build/teste_sem_admin.exe
ls -la ../release
