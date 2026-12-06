"""Correções do port do Silent Hill no PSXRecomp baixado (psxrecomp/, versão de framework_pins.txt).

O gerar.ps1 roda este script antes de compilar; ele pode rodar de novo sem mudar nada
(cada correção tem uma marca). Mexe só nos arquivos do framework na pasta do jogador.

1. compile_overlays.py: "fragment cache-key collision/stale pair" deixa de derrubar a
   rodada. Mapas diferentes do Silent Hill carregam código no mesmo endereço (região
   0x80091000), e um fragmento com a mesma função (entrada + CRC do código) já compilado
   antes, a partir de um C vizinho diferente, fazia toda rodada sair com erro. Com a
   rodada "falha", o runtime espera cada vez mais antes da próxima (até 5 minutos), e o
   código de uma área nova fica no interpretador nesse tempo. Agora o fragmento fica com
   o DLL que já existe (ou no interpretador), como os outros pulos seguros.
   (O tools/compile_overlays.py entra no hash do gerador de código: o gerar.ps1 refaz o
   recompilador com o ensure-emitters depois deste script.)

2. gpu_gl_renderer.c: "cor de TV" nos quadros 3D. As texturas do Silent Hill têm ruído de
   cor (fotos com grão, paleta de 4/8 bits); no PS1 a TV recebia vídeo composto/RF, que
   borra a cor e deixa o brilho, e esse ruído não aparecia. Ampliado num monitor nítido,
   vira pontinhos verdes, vermelhos e azuis que piscam com o movimento. O shader de
   apresentação ganha um borrão só de cor (Cb/Cr BT.601) de +/-2 pixels do PS1 na
   horizontal e +/-1 linha na vertical, como o filtro de cor de uma TV PAL; o brilho
   (luma) fica intacto. Liga com gl_renderer_set_tv_chroma(1) (mod sh1.cor-de-tv).
   Não entra no hash do gerador de código (é runtime).

3. release_stage.py: o TinyCC das fases no Linux sem o make. O PSXRecomp compila o tcc
   0.9.27 (o compilador das fases do jogo no SteamOS, que não tem compilador) com o make,
   que o SteamOS também não tem: a montagem parava em "No such file or directory: 'make'"
   e as fases ficavam no interpretador. Sem make, agora: o tcc.c como fonte única (o padrão
   do próprio tcc 0.9.27), a libtcc1.a pelo tcc novo (os objetos x86_64 do lib/Makefile,
   sem o bcheck.o, como o BCHECK_O= do PSXRecomp) e os cabeçalhos do musl copiados como o
   "make install-headers" faz (com as regras sed do próprio musl).
   E o tcc 0.9.27 não grava o PT_GNU_STACK nos .so; sem ele, o glibc 2.41 ou mais novo
   (o SteamOS da Legion de teste tem o 2.44) recusa abrir a fase compilada ("cannot enable
   executable stack"), com make ou sem. O tccelf.c ganha o PT_GNU_STACK (pilha não
   executável) antes de compilar, e a montagem é sempre esta, tenha make ou não.
   Não entra no hash do gerador de código.

uso: python patches/psxrecomp_sh1.py [pasta do psxrecomp]
"""
import os
import sys

# ---------------------------------------------------------------- 1. compile_overlays.py
MARCA_OVL = 'silent-hill-pc: pair conflict'

ANTES_OVL = """                    stats.add_skip()
                    return
                key = _interior_fail_key("""
DEPOIS_OVL = """                    stats.add_skip()
                    return
                if status.startswith('fragment cache-key collision/stale pair'):
                    # silent-hill-pc: pair conflict. A DLL with this key (same
                    # entry + code CRC) was built earlier from different
                    # surrounding C; keep it (or the interpreter) instead of
                    # failing the run, which backs autocompile off for minutes.
                    print(f'  fragment 0x{entry:08X} kept cached/interpreted: '
                          f'{status}')
                    stats.add_skip()
                    return
                key = _interior_fail_key("""

# ---------------------------------------------------------------- 2. gpu_gl_renderer.c
MARCA_TV = 'silent-hill-pc: cor de TV'

TROCAS_TV = [
    # o uniform no shader de apresentação
    (r'''    "uniform int  u_chroma;   /* [video] fmv_chroma_smoothing (24-bit frames) */\n"
''',
     r'''    "uniform int  u_chroma;   /* [video] fmv_chroma_smoothing (24-bit frames) */\n"
    "uniform float u_tvchroma; /* silent-hill-pc: cor de TV (texels por pixel do PS1; 0 = desligada) */\n"
'''),
    # o borrão de cor, depois do da FMV e antes das scanlines
    (r'''    "    c.rgb = clamp(vec3(y + 1.402 * cc.y, y - 0.344136 * cc.x - 0.714136 * cc.y, y + 1.772 * cc.x), 0.0, 1.0);\n"
    "  }\n"
    "  c.rgb = psx_scanline(c.rgb, v_uv.y);\n"
''',
     r'''    "    c.rgb = clamp(vec3(y + 1.402 * cc.y, y - 0.344136 * cc.x - 0.714136 * cc.y, y + 1.772 * cc.x), 0.0, 1.0);\n"
    "  }\n"
    /* silent-hill-pc: cor de TV. Cb/Cr de uma janela binomial de 5x3 pixels do PS1
     * (1 4 6 4 1 na horizontal, 1 2 1 na vertical), luma do próprio pixel. */
    "  if (u_tvchroma > 0.0) {\n"
    "    vec2 ts = 1.0 / vec2(textureSize(u_tex, 0));\n"
    "    vec2 lo = min(u_uv_rect.xy, u_uv_rect.zw), hi = max(u_uv_rect.xy, u_uv_rect.zw);\n"
    "    vec2 cc = vec2(0.0); float ws = 0.0;\n"
    "    for (int j = -1; j <= 1; j++) for (int i = -2; i <= 2; i++) {\n"
    "      vec3 s = texture(u_tex, clamp(v_uv + vec2(float(i), float(j)) * u_tvchroma * ts, lo, hi)).rgb;\n"
    "      float w = (i == 0 ? 6.0 : (abs(i) == 1 ? 4.0 : 1.0)) * (j == 0 ? 2.0 : 1.0);\n"
    "      cc += w * vec2(dot(s, vec3(-0.168736, -0.331264, 0.5)), dot(s, vec3(0.5, -0.418688, -0.081312)));\n"
    "      ws += w;\n"
    "    }\n"
    "    cc /= ws;\n"
    "    float y = dot(c.rgb, vec3(0.299, 0.587, 0.114));\n"
    "    c.rgb = clamp(vec3(y + 1.402 * cc.y, y - 0.344136 * cc.x - 0.714136 * cc.y, y + 1.772 * cc.x), 0.0, 1.0);\n"
    "  }\n"
    "  c.rgb = psx_scanline(c.rgb, v_uv.y);\n"
'''),
    # o estado e a função que o mod chama
    ('static GLint s_present_uChroma = -1;\n',
     'static GLint s_present_uChroma = -1;\n'
     'static GLint s_present_uTvChroma = -1;   /* silent-hill-pc: cor de TV */\n'
     'static int s_tv_chroma = 0;\n'),
    ('int gl_renderer_fmv_chroma_smoothing(void) { return s_fmv_chroma; }\n',
     'int gl_renderer_fmv_chroma_smoothing(void) { return s_fmv_chroma; }\n'
     '/* silent-hill-pc: cor de TV nos quadros 3D (o mod sh1.cor-de-tv liga na ativação) */\n'
     'void gl_renderer_set_tv_chroma(int on) {\n'
     '    GL_RT_SYNC("tv_chroma");\n'
     '    s_tv_chroma = on ? 1 : 0;\n'
     '}\n'),
    # a localização do uniform
    ('''            s_present_uChroma =
                p_glGetUniformLocation(s_present_prog, "u_chroma");
''',
     '''            s_present_uChroma =
                p_glGetUniformLocation(s_present_prog, "u_chroma");
            s_present_uTvChroma =
                p_glGetUniformLocation(s_present_prog, "u_tvchroma");
'''),
    # só nos quadros 3D (present_target_quad); zerado depois, para a FMV e o resto
    ('''    p_glUniform4f(s_present_uUvRect, u0, v0, u1, v1);
    p_glBindVertexArray(s_present_vao);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    p_glBindVertexArray(0);
    p_glUseProgram(0);
}
''',
     '''    p_glUniform4f(s_present_uUvRect, u0, v0, u1, v1);
    if (s_present_uTvChroma >= 0)
        p_glUniform1f(s_present_uTvChroma, s_tv_chroma ? (float)(src_scale > 1 ? src_scale : 1) : 0.f);
    p_glBindVertexArray(s_present_vao);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    if (s_present_uTvChroma >= 0) p_glUniform1f(s_present_uTvChroma, 0.f);
    p_glBindVertexArray(0);
    p_glUseProgram(0);
}
'''),
]


# ---------------------------------------------------------------- 3. release_stage.py
MARCA_TCC = 'silent-hill-pc: tcc das fases'

ANTES_TCC = '''    Needs a host C compiler and make on the PACKAGING machine only."""
    work = os.path.join(dl_cache, 'tcc_linux_build')
'''
DEPOIS_TCC = '''    Needs a host C compiler and make on the PACKAGING machine only."""
    # silent-hill-pc: tcc das fases, built without make and writing PT_GNU_STACK (see below)
    return _sh1_stage_linux_tcc(toolchain, dl_cache, pins, log=log)
    work = os.path.join(dl_cache, 'tcc_linux_build')
'''
FUNCOES_TCC = '''

# ---------------------------------------------------------------------------
# silent-hill-pc: tcc das fases. The same overlay_toolchain/tcc/ bundle as
# stage_linux_tcc, with two differences:
# - built without make, which SteamOS lacks (the staging used to die on
#   "No such file or directory: 'make'" and every overlay stayed interpreted
#   on a Steam Deck);
# - its .so carry PT_GNU_STACK. tcc 0.9.27 writes none, so the loader takes
#   them as needing an executable stack, and glibc 2.41+ refuses to dlopen
#   them ("cannot enable executable stack as shared object requires"): with
#   make or without, every overlay stayed interpreted on current distros.
def _sh1_tcc_gnu_stack(tccelf):
    """tccelf.c: a DLL gets 4 program headers instead of 3, the two PT_LOAD
    (layout_sections), a PT_GNU_STACK without PF_X and PT_DYNAMIC, which
    fill_unloadable_phdr puts last."""
    with open(tccelf, encoding='latin-1') as f:
        t = f.read()
    trocas = [
        ('        phnum = 3;\\n',
         '        phnum = 4; /* silent-hill-pc: + PT_GNU_STACK */\\n'),
        ('    /* if dynamic section, then add corresponding program header */\\n',
         '    /* silent-hill-pc: PT_GNU_STACK in a DLL (no executable stack) */\\n'
         '    if (!interp && phnum == 4) {\\n'
         '        ph = &phdr[2];\\n'
         '        ph->p_type = PT_GNU_STACK;\\n'
         '        ph->p_flags = PF_R | PF_W;\\n'
         '        ph->p_align = 16;\\n'
         '    }\\n\\n'
         '    /* if dynamic section, then add corresponding program header */\\n'),
    ]
    for antes, depois in trocas:
        if t.count(antes) != 1:
            _die('tccelf.c: %r found %d times (tcc %s?)' % (antes.strip(), t.count(antes), '0.9.27'))
        t = t.replace(antes, depois)
    with open(tccelf, 'w', encoding='latin-1', newline='') as f:
        f.write(t)


def _sh1_musl_headers(msrc, dest, arch='x86_64'):
    """musl's `make install-headers ARCH=x86_64` by hand: include/*.h and
    include/*/*.h, then arch/generic/bits/*.h overridden by arch/<arch>/bits/*.h,
    bits/alltypes.h from musl's own tools/mkalltypes.sed and bits/syscall.h
    from syscall.h.in plus its __NR_ -> SYS_ lines (musl's Makefile rules)."""
    inc = os.path.join(msrc, 'include')
    for root, _dirs, files in os.walk(inc):
        rel = os.path.relpath(root, inc)
        if rel != '.' and os.sep in rel:
            continue
        for f in files:
            if f.endswith('.h'):
                out = os.path.join(dest, rel, f) if rel != '.' else os.path.join(dest, f)
                _mkdirs(os.path.dirname(out))
                shutil.copy2(os.path.join(root, f), out)
    bits = _mkdirs(os.path.join(dest, 'bits'))
    for d in ('generic', arch):
        b = os.path.join(msrc, 'arch', d, 'bits')
        for f in sorted(os.listdir(b)):
            if f.endswith('.h'):
                shutil.copy2(os.path.join(b, f), os.path.join(bits, f))
    r = subprocess.run(['sed', '-f', os.path.join(msrc, 'tools', 'mkalltypes.sed'),
                        os.path.join(msrc, 'arch', arch, 'bits', 'alltypes.h.in'),
                        os.path.join(msrc, 'include', 'alltypes.h.in')],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0 or 'typedef' not in r.stdout:
        _die('musl alltypes.h (sed) failed (exit %d): %s' % (r.returncode, r.stdout[-2000:]))
    with open(os.path.join(bits, 'alltypes.h'), 'w', encoding='utf-8') as f:
        f.write(r.stdout)
    with open(os.path.join(msrc, 'arch', arch, 'bits', 'syscall.h.in'), encoding='utf-8') as f:
        sc = f.read()
    extra = ''.join(l.replace('__NR_', 'SYS_', 1) + '\\n' for l in sc.splitlines() if '__NR_' in l)
    with open(os.path.join(bits, 'syscall.h'), 'w', encoding='utf-8') as f:
        f.write(sc + extra)


def _sh1_stage_linux_tcc(toolchain, dl_cache, pins, log=print):
    """stage_linux_tcc without make and with PT_GNU_STACK: tcc.c as one source (tcc 0.9.27's own
    default, ONE_SOURCE=1, after its configure wrote config.h), libtcc1.a by
    the new tcc itself (lib/Makefile's x86_64 objects; no bcheck.o, as with
    BCHECK_O=), musl's headers by _sh1_musl_headers. Same layout as
    stage_linux_tcc, so compile_overlays.py's _tcc_bundle_args applies."""
    import shlex
    work = os.path.join(dl_cache, 'tcc_linux_build')
    if os.path.isdir(work):
        shutil.rmtree(work)
    _mkdirs(work)
    src = get_pinned_archive(pins['tcc_source_url'], pins['tcc_sha256'],
                             os.path.join(dl_cache, _url_basename(pins['tcc_source_url'])),
                             log=log)
    top = 'tcc-' + pins['tcc_version']
    _extract_tar_top_level(src, work, top)
    tcc_src = os.path.join(work, top)
    _sh1_tcc_gnu_stack(os.path.join(tcc_src, 'tccelf.c'))
    cc = shlex.split(os.environ.get('CC', 'cc'))
    sysroot = os.environ.get('CMAKE_SYSROOT', '')
    sr = ['--sysroot=' + sysroot] if sysroot and os.path.isdir(sysroot) else []
    _run_build(['sh', './configure', '--prefix=' + os.path.join(work, 'inst'),
                '--cc=' + ' '.join(cc + sr), '--extra-cflags=-O2'], tcc_src, 'tcc configure')
    _run_build(cc + sr + ['-o', 'tcc', 'tcc.c', '-I.', '-DTCC_TARGET_X86_64', '-O2',
                          '-fno-strict-aliasing', '-w', '-lm', '-ldl'],
               tcc_src, 'tcc build (no make)')
    objs = []
    for name in ('libtcc1.c', 'alloca86_64.S', 'alloca86_64-bt.S', 'va_list.c'):
        o = os.path.join('lib', name.rsplit('.', 1)[0] + '.o')
        _run_build(['./tcc', '-B' + tcc_src, '-c', os.path.join('lib', name), '-o', o],
                   tcc_src, 'libtcc1 ' + name)
        objs.append(o)
    _run_build(['./tcc', '-ar', 'rcs', 'libtcc1.a'] + objs, tcc_src, 'libtcc1.a')

    musl = get_pinned_archive(pins['musl_url'], pins['musl_sha256'],
                              os.path.join(dl_cache, _url_basename(pins['musl_url'])),
                              log=log)
    mtop = 'musl-' + pins['musl_version']
    _extract_tar_top_level(musl, work, mtop)

    dest = os.path.join(toolchain, 'tcc')
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    _mkdirs(dest)
    shutil.copy2(os.path.join(tcc_src, 'tcc'), os.path.join(dest, 'tcc'))
    os.chmod(os.path.join(dest, 'tcc'), 0o755)
    shutil.copy2(os.path.join(tcc_src, 'libtcc1.a'), dest)
    shutil.copytree(os.path.join(tcc_src, 'include'), os.path.join(dest, 'include'))
    _sh1_musl_headers(os.path.join(work, mtop), os.path.join(dest, 'libc-include'))
    adapt_musl_headers_for_tcc(os.path.join(dest, 'libc-include'))
    shutil.copy2(os.path.join(work, mtop, 'COPYRIGHT'),
                 os.path.join(dest, 'libc-include', 'COPYRIGHT'))
    stage_tcc_notice(dest, pins)
    shutil.rmtree(work)
    log('TinyCC %s built from source without make (.so with PT_GNU_STACK), with musl %s headers -> %s'
        % (pins['tcc_version'], pins['musl_version'], dest))
'''


def corrige_tcc(arq):
    crlf, t = ler(arq)
    if MARCA_TCC in t:
        return 'ja estava aplicado'
    n = t.count(ANTES_TCC)
    if n != 1:
        raise SystemExit('%s: o trecho a corrigir apareceu %d vezes (esperava 1); '
                         'a versão do PSXRecomp mudou?' % (arq, n))
    t = t.replace(ANTES_TCC, DEPOIS_TCC)
    t = t.rstrip('\n') + '\n' + FUNCOES_TCC
    gravar(arq, crlf, t)
    return 'corrigido'


def ler(arq):
    b = open(arq, 'rb').read()
    return b'\r\n' in b, b.decode('utf-8').replace('\r\n', '\n')


def gravar(arq, crlf, t):
    if crlf:
        t = t.replace('\n', '\r\n')
    open(arq, 'wb').write(t.encode('utf-8'))


def corrige_overlays(arq):
    crlf, t = ler(arq)
    if MARCA_OVL in t:
        return 'ja estava aplicado'
    n = t.count(ANTES_OVL)
    if n != 2:
        raise SystemExit('%s: o trecho a corrigir apareceu %d vezes (esperava 2); '
                         'a versão do PSXRecomp mudou?' % (arq, n))
    gravar(arq, crlf, t.replace(ANTES_OVL, DEPOIS_OVL))
    return 'corrigido'


def corrige_tv(arq):
    crlf, t = ler(arq)
    if MARCA_TV in t:
        return 'ja estava aplicado'
    for antes, depois in TROCAS_TV:
        n = t.count(antes)
        if n != 1:
            raise SystemExit('%s: um trecho a corrigir apareceu %d vezes (esperava 1); '
                             'a versão do PSXRecomp mudou? (%s)' % (arq, n, antes.strip()[:60]))
        t = t.replace(antes, depois)
    gravar(arq, crlf, t)
    return 'corrigido'


def main():
    raiz = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'psxrecomp')
    for rel in ('overlay_toolchain/compile_overlays.py', 'tools/compile_overlays.py'):
        arq = os.path.join(raiz, rel)
        if os.path.isfile(arq):
            print('psxrecomp_sh1: %s %s' % (rel, corrige_overlays(arq)))
    rel = 'runtime/src/gpu_gl_renderer.c'
    print('psxrecomp_sh1: %s %s' % (rel, corrige_tv(os.path.join(raiz, rel))))
    rel = 'tools/release_stage.py'
    print('psxrecomp_sh1: %s %s' % (rel, corrige_tcc(os.path.join(raiz, rel))))


if __name__ == '__main__':
    main()
