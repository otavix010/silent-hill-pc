#!/usr/bin/env bash
# Gera e compila o Silent Hill (PlayStation, versão europeia) no Linux / SteamOS, a partir da SUA cópia
# do disco. As mesmas etapas do gerar.ps1, com o jogo nativo (o PSXRecomp compila para Linux com o
# compilador portátil dele, que traz as bibliotecas: não precisa instalar pacotes do sistema).
#   1. confere o Python e o Git, baixa o PSXRecomp (versões fixadas) e o compilador dele;
#   2. confere o disco: tem que ser o Silent Hill europeu, SLES-01514 (cópia Redump);
#   3. traduz o código do jogo para C (generated/), aqui;
#   4. compila (build-release/SilentHill);
#   5. deixa o jogar.sh pronto.
# Cada etapa pula se já foi feita; os logs e as marcas ficam em out/gerar_linux/.
#
# Uso: bash scripts/linux/gerar.sh --disco <.cue/.chd, a pasta com eles ou um .zip/.7z/.rar>
#      [--de 3_traduzir]   refaz desta etapa em diante (depois de atualizar o port)
#      [--refazer]         refaz tudo
set -u
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="$R/out/gerar_linux"
PSXRECOMP_URL='https://github.com/mstan/psxrecomp.git'
PSXRECOMP_SHA='7097d5367d37e228ce95e4d2b38739d619904fd7'
RECOMPUI_URL='https://github.com/RetroPortingToolKit/recomp-ui.git'
RECOMPUI_SHA='3f1d6f122a58823614abce14f5b86f4d165a629c'
# compilador portátil do PSXRecomp (cmake, ninja, clang e um sysroot com as bibliotecas), para o
# SteamOS e outros sistemas sem compilador instalado
TC_URL='https://github.com/RetroPortingToolKit/RetroPorting-Toolchains/releases/download/v1.0.14/cmake-clang-v1-linux-x64.zip'
TC_DADOS="${XDG_DATA_HOME:-$HOME/.local/share}/retcomm"
TC_ENV="$TC_DADOS/toolchains/cmake-clang-v1/latest/env.sh"

msg() { echo "[gerar] $*"; }
erro() { echo "[gerar] ERRO: $*" >&2; exit 1; }

DISCO=''; DE=''; REFAZER=0
while [ $# -gt 0 ]; do
    case "$1" in
        --disco) DISCO="${2:-}"; shift 2 ;;
        --de) DE="${2:-}"; shift 2 ;;
        --refazer) REFAZER=1; shift ;;
        *) erro "opção desconhecida: $1" ;;
    esac
done
case "$R" in *' '*) erro "coloque o projeto numa pasta sem espaços (agora: $R)" ;; esac
mkdir -p "$OUT" || erro "não deu para criar $OUT"
if [ -n "$DE" ]; then
    n="${DE%%_*}"
    case "$n" in ''|*[!0-9]*) erro "--de espera o nome de uma etapa, como 3_traduzir (veio: $DE)" ;; esac
    for m in "$OUT"/*.ok; do
        [ -e "$m" ] || continue
        k="$(basename "$m")"; k="${k%%_*}"
        [ "$k" -ge "$n" ] 2>/dev/null && rm -f "$m"
    done
fi

LOG=''
# roda um comando com a saída no log da etapa; falha = o fim do log e o erro
executa() {
    echo "> $*" >> "$LOG"
    "$@" >> "$LOG" 2>&1
    local c=$?
    if [ $c -ne 0 ]; then
        tail -n 25 "$LOG"
        erro "falhou (código $c): $*  (log completo: $LOG)"
    fi
}
etapa() {   # $1 nome, $2 função
    local marca="$OUT/$1.ok"
    if [ -e "$marca" ] && [ $REFAZER -eq 0 ]; then msg "$1: já feita (pulando)"; return; fi
    LOG="$OUT/$1.log"
    echo "== $1 $(date)" > "$LOG"
    msg "$1 ..."
    local t0=$SECONDS
    "$2"
    date > "$marca"
    msg "$1: ok ($((SECONDS - t0)) s)"
}

# ---------------------------------------------------------------------------- ferramentas
PY=''
for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        PY="$(command -v "$c")"; break
    fi
done
[ -n "$PY" ] || erro "falta o Python 3.10 ou mais novo (no SteamOS ele já vem; em outras distribuições, instale o pacote python3)"
command -v git >/dev/null 2>&1 || erro "falta o Git (instale o pacote git da sua distribuição)"

# um submódulo na versão fixada (com os submódulos dele); --force descarta as correções de patches/,
# aplicadas de novo depois, se a versão mudar
submodulo() {   # pasta url sha
    local p="$R/$1"
    if [ -d "$p/.git" ] || [ -f "$p/.git" ]; then
        [ "$(git -C "$p" rev-parse HEAD 2>/dev/null)" = "$3" ] && return
    else
        rm -rf "$p"
        executa git clone --quiet "$2" "$p"
    fi
    executa git -C "$p" -c advice.detachedHead=false checkout --force --quiet "$3"
    executa git -C "$p" submodule update --init --recursive --quiet
}
# correções nossas no PSXRecomp baixado e o recompilador refeito em cima delas: o
# tools/compile_overlays.py entra no hash do gerador de código, e o runtime recusa (todas as fases no
# interpretador) um psxrecomp-game com o hash de antes
# --no-download (e o --no-toolchain-download do generate e do rebuild): no Linux, sem ele o PSXRecomp
# desta versão confere o compilador e depois exige o passo que só existe no Windows ("Toolchain ensure
# succeeded but bin/ is not usable for emitters"); com ele, usa o cmake/ninja/clang do PATH (o do
# sistema ou o portátil que a etapa 1 ativou)
corrige_framework() {
    executa "$PY" "$R/patches/psxrecomp_sh1.py" "$R/psxrecomp"
    executa "$PY" "$R/psxrecomp/psxrecomp_cli.py" ensure-emitters --project-root "$R" --no-download
}
# cmake, ninja e um compilador C/C++ do sistema (numa distribuição com eles instalados, o PSXRecomp
# usa esses)
tem_nativas() {
    command -v cmake >/dev/null 2>&1 && command -v ninja >/dev/null 2>&1 || return 1
    command -v cc >/dev/null 2>&1 || command -v gcc >/dev/null 2>&1 || command -v clang >/dev/null 2>&1 || return 1
    command -v c++ >/dev/null 2>&1 || command -v g++ >/dev/null 2>&1 || command -v clang++ >/dev/null 2>&1
}
# põe o compilador portátil no PATH desta geração (só aqui: nada muda no sistema nem no .bashrc)
ativa_pack() {
    [ -f "$TC_ENV" ] || return 1
    # shellcheck disable=SC1090
    . "$TC_ENV"
}
e_ferramentas() {
    msg 'baixando o PSXRecomp e a interface dele (versões fixadas)'
    submodulo psxrecomp "$PSXRECOMP_URL" "$PSXRECOMP_SHA"
    submodulo recomp-ui "$RECOMPUI_URL" "$RECOMPUI_SHA"
    if tem_nativas; then
        msg 'compilador: o do sistema (cmake, ninja e C/C++ instalados)'
        executa "$PY" "$R/psxrecomp/psxrecomp_cli.py" ensure-toolchain --project-root "$R"
        return
    fi
    # Sem compilador no sistema (SteamOS): o PSXRecomp desta versão não baixa o pacote dele sozinho no
    # Linux, só instala de um .zip. Baixamos a versão fixada uma vez e instalamos com o HOME numa pasta
    # temporária, porque o instalador acrescentaria o pacote ao PATH no .bashrc do usuário.
    if [ ! -f "$TC_ENV" ]; then
        command -v curl >/dev/null 2>&1 || erro 'falta o curl para baixar o compilador portátil'
        local tmp="$R/out/tc_tmp"
        rm -rf "$tmp"; mkdir -p "$tmp/home" || erro "não deu para criar $tmp"
        msg 'baixando o compilador portátil do PSXRecomp (cmake-clang-v1 1.0.14, ~830 MB, uma vez só; instalado em ~/.local/share/retcomm, ~2,5 GB)'
        executa curl -fL --retry 3 --silent --show-error -o "$tmp/cmake-clang-v1-linux-x64.zip" "$TC_URL"
        executa env HOME="$tmp/home" RETCOMM_DATA_HOME="$TC_DADOS" "$PY" "$R/psxrecomp/psxrecomp_cli.py" \
            ensure-toolchain --project-root "$R" --from-zip "$tmp/cmake-clang-v1-linux-x64.zip"
        rm -rf "$tmp"
    fi
    ativa_pack || erro "o compilador portátil não ficou em $TC_ENV (veja $LOG)"
    tem_nativas || erro "o compilador portátil não tem cmake/ninja/clang que rodem (veja $LOG)"
    msg "compilador: o portátil ($(dirname "$TC_ENV"))"
}

# ---------------------------------------------------------------------------- disco
# o .cue ou o .chd: o próprio arquivo, o primeiro numa pasta (até dois níveis abaixo), ou dentro de
# um .zip/.7z/.rar extraído uma vez para disco/
acha_imagem() {
    local a
    a="$(find "$1" -maxdepth 3 -type f -iname '*.cue' 2>/dev/null | sort | head -n 1)"
    [ -n "$a" ] || a="$(find "$1" -maxdepth 3 -type f -iname '*.chd' 2>/dev/null | sort | head -n 1)"
    echo "$a"
}
extrai() {   # arquivo destino
    case "${1,,}" in
        *.zip) "$PY" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$1" "$2" ;;
        *) if command -v bsdtar >/dev/null 2>&1; then bsdtar -xf "$1" -C "$2"
           elif command -v 7z >/dev/null 2>&1; then 7z x -y -o"$2" "$1" >/dev/null
           else return 9; fi ;;
    esac
}
acha_disco() {
    local d="$1" i a
    if [ -d "$d" ]; then
        i="$(acha_imagem "$d")"
        [ -n "$i" ] && { echo "$i"; return; }
        a="$(find "$d" -maxdepth 1 -type f \( -iname '*.zip' -o -iname '*.7z' -o -iname '*.rar' \) | head -n 2)"
        [ "$(printf '%s\n' "$a" | grep -c .)" = 1 ] && { acha_disco "$a"; return; }
        erro "não achei um .cue ou .chd em $d"
    fi
    [ -f "$d" ] || erro "não achei $d"
    case "${d,,}" in
        *.cue|*.chd) echo "$d"; return ;;
        *.bin) i="${d%.*}.cue"; [ -f "$i" ] && { echo "$i"; return; }; erro "escolha o .cue que acompanha $d" ;;
        *.zip|*.7z|*.rar) ;;
        *) erro "o disco tem que ser o .cue, o .chd, a pasta com eles ou um .zip/.7z/.rar ($d)" ;;
    esac
    local dx="$R/disco"
    i=''
    [ -d "$dx" ] && i="$(acha_imagem "$dx")"
    if [ -z "$i" ]; then
        msg "extraindo $d para $dx" >&2
        mkdir -p "$dx"
        extrai "$d" "$dx"
        local c=$?
        [ $c -eq 9 ] && erro "para abrir $d falta o bsdtar ou o 7z; extraia o arquivo numa pasta e escolha o .cue"
        [ $c -ne 0 ] && erro "falhou a extração de $d ($c). Extraia o arquivo numa pasta e escolha o .cue."
        i="$(acha_imagem "$dx")"
    fi
    [ -n "$i" ] || erro "não achei um .cue ou .chd dentro de $d"
    echo "$i"
}
IMAGEM="$OUT/disco.txt"   # o disco escolhido, para as etapas seguintes
e_disco() {
    [ -n "$DISCO" ] || erro 'falta o disco: --disco <o .cue, o .chd ou a pasta com eles>'
    local img
    img="$(acha_disco "$DISCO")" || exit 1
    [ -n "$img" ] || exit 1
    msg "disco: $img"
    echo "> verify-disc $img" >> "$LOG"
    "$PY" "$R/psxrecomp/psxrecomp_cli.py" verify-disc --config "$R/game.toml" --project-root "$R" --disc "$img" >> "$LOG" 2>&1
    local c=$?
    [ $c -eq 3 ] && erro "este disco não é o Silent Hill europeu (SLES-01514) esperado: o port só serve para essa versão (a cópia Redump, 'Silent Hill (Europe) (En,Fr,De,Es,It)'). Veja $LOG"
    [ $c -ne 0 ] && erro "falhou a conferência do disco (código $c). Veja $LOG"
    echo "$img" > "$IMAGEM"
}

# ---------------------------------------------------------------------------- tradução e compilação
e_traduzir() {
    corrige_framework   # também no --de 3_traduzir, depois de atualizar o port
    msg 'traduzindo o código do jogo para C (generated/)'
    executa "$PY" "$R/psxrecomp/psxrecomp_cli.py" generate --config "$R/game.toml" --project-root "$R" --no-toolchain-download --disc "$(head -n 1 "$IMAGEM")"
}
e_compilar() {
    corrige_framework   # também no --de 4_compilar
    msg 'compilando (leva alguns minutos)'
    executa "$PY" "$R/psxrecomp/psxrecomp_cli.py" rebuild --config "$R/game.toml" --project-root "$R" --build-dir "$R/build-release" --no-pgo --no-toolchain-download
    [ -x "$R/build-release/SilentHill" ] || erro 'a compilação terminou sem o build-release/SilentHill'
    # recompilador e runtime com o mesmo hash, senão o jogo recusa compilar as fases e roda tudo no
    # interpretador (bem mais lento) sem avisar ninguém
    local tk="$R/build-release/overlay_toolchain" hrec='' hrun=''
    [ -x "$tk/psxrecomp-game" ] && hrec="$("$tk/psxrecomp-game" --codegen-hash 2>/dev/null | head -n 1 | tr -d '[:space:]')"
    [ -f "$tk/include/overlay_codegen_hash.h" ] && \
        hrun="$(sed -n 's/.*PSX_OVERLAY_CODEGEN_HASH[[:space:]]\{1,\}0x\([0-9A-Fa-f]\{1,\}\).*/\1/p' "$tk/include/overlay_codegen_hash.h" | head -n 1)"
    if [ -n "$hrec" ] && [ -n "$hrun" ] && [ "$hrec" != "$hrun" ]; then
        erro "o recompilador (hash $hrec) não bate com o runtime (hash $hrun): as fases rodariam no interpretador. Rode de novo com --de 3_traduzir."
    fi
    msg "recompilador e runtime conferidos (hash ${hrun:-?})"
}
e_jogar() {
    cat > "$R/jogar.sh" <<'EOF'
#!/usr/bin/env bash
# Abre o Silent Hill gerado (sem o mini-launcher do PSXRecomp; as opções ficam no Otavix Launcher).
cd "$(dirname "${BASH_SOURCE[0]}")/build-release" || exit 1
export PSX_NO_LAUNCHER=1
exec ./SilentHill "$@"
EOF
    chmod +x "$R/jogar.sh"
}

# numa geração que retoma depois da etapa 1, o compilador portátil já instalado volta ao PATH
tem_nativas || ativa_pack
etapa 1_ferramentas e_ferramentas
etapa 2_disco e_disco
[ -f "$IMAGEM" ] || erro "falta o disco: rode com --disco <o .cue, o .chd ou a pasta com eles>"
etapa 3_traduzir e_traduzir
etapa 4_compilar e_compilar
etapa 5_jogar e_jogar
msg "pronto. Para jogar: $R/jogar.sh"
