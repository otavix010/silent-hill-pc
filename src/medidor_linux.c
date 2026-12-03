/*
 * Medidor de desempenho (mod sh1.medidor) no Linux: o do Windows usa os contadores do sistema
 * (PDH), a DXGI e uma janela GDI por cima do jogo, que não existem aqui. O plugin continua
 * registrado (o manifesto do mod o declara) e só avisa no log; no Linux/SteamOS o desempenho
 * aparece pela sobreposição da Steam ou pelo MangoHud.
 */
#include <stdio.h>
#include <stdlib.h>

#include "mod_plugins.h"

#define PLUGIN "sh1.medidor"

static void ativa(void)
{
    const char *e = getenv("SH_OSD");
    if (e && *e == '1') {
        printf("[medidor] no Linux o medidor do port não aparece: use o desempenho da Steam ou o MangoHud\n");
        fflush(stdout);
    }
}

PSX_MOD_CONSTRUCTOR(sh1_registra_medidor)
{
    (void)psx_mod_register_activation_plugin(PLUGIN, ativa);
}
