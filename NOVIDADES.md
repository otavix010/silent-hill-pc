# Novidades do port

O Otavix Launcher mostra este arquivo na página "Novidades" do jogo. Cada atualização tem um título
"## <data> · <versão>" e o texto em português (### pt), inglês (### en) e, quando houver, espanhol (### es).
As mais novas ficam em cima.

## 06/12/2026 · 0.3.1
### pt
- **Fases compiladas também no Linux:** as fases do jogo agora são compiladas no Linux e no SteamOS, como no Windows, em vez de rodar no interpretador. Antes, a preparação do compilador das fases parava no SteamOS (que não tem o `make`) e o jogo ficava sem ele.
### en
- **Compiled stages on Linux too:** the game's stages are now compiled on Linux and SteamOS, just like on Windows, instead of running in the interpreter. Previously, setting up the stage compiler stopped on SteamOS (which has no `make`), leaving the game without it.
### es
- **Fases compiladas también en Linux:** las fases del juego ahora se compilan en Linux y SteamOS, igual que en Windows, en lugar de ejecutarse en el intérprete. Antes, la preparación del compilador de las fases se detenía en SteamOS (que no tiene `make`) y el juego se quedaba sin él.

## 05/12/2026 · 0.3.0
### pt
- **Versão para Linux e SteamOS (beta):** o Silent Hill agora também roda nativo no Linux, gerado a partir da sua cópia do disco, como no Windows.
- **Nada para instalar no SteamOS:** o compilador necessário é baixado automaticamente na primeira geração (~830 MB).
- **Fases interpretadas no Linux:** nesta versão, as fases do jogo rodam no interpretador (no Windows elas são compiladas), por isso podem ficar mais lentas que no Windows.
### en
- **Linux and SteamOS version (beta):** Silent Hill now also runs natively on Linux, generated from your own copy of the disc, just like on Windows.
- **Nothing to install on SteamOS:** the required compiler is downloaded automatically on the first generation (~830 MB).
- **Interpreted stages on Linux:** in this version the game's stages run in the interpreter (on Windows they are compiled), so they may run slower than on Windows.
### es
- **Versión para Linux y SteamOS (beta):** Silent Hill ahora también funciona de forma nativa en Linux, generado a partir de tu copia del disco, igual que en Windows.
- **Nada que instalar en SteamOS:** el compilador necesario se descarga automáticamente en la primera generación (~830 MB).
- **Fases interpretadas en Linux:** en esta versión, las fases del juego se ejecutan en el intérprete (en Windows se compilan), por lo que pueden ir más lentas que en Windows.

## 26/10/2026 · 0.2.1
### pt
- **Fim da câmera lenta e do som picotando em PCs mais modestos:** o mod Fluidez 50 FPS (ligado por padrão) dobra a CPU emulada do PlayStation. Num PC em que isso passava do que um núcleo aguenta, o jogo inteiro andava mais devagar, o som picotava (como no rádio ao sair do café) e o medidor caía para perto de 49. Agora o Fluidez se ajusta sozinho: nas cenas pesadas o jogo pode desenhar menos quadros, mas sempre na velocidade certa e com o som inteiro. Em PCs com folga nada muda.
### en
- **No more slow motion or crackling sound on more modest PCs:** the 50 FPS fluidity mod (on by default) doubles the emulated PlayStation CPU. On a PC where that went past what one core can handle, the whole game ran slower, the sound crackled (as with the radio when leaving the café) and the meter dropped to around 49. Fluidity now adjusts itself: in heavy scenes the game may draw fewer frames, but always at the right speed and with clean sound. PCs with headroom see no change.

## 25/10/2026 · 0.2.0
### pt
- **Controle reconhecido num PC novo:** num PC que nunca tinha aberto o jogo, o controle era ignorado e só o teclado funcionava. Agora o jogador 1 usa o primeiro controle conectado, e o teclado continua valendo junto.
- **Cor de TV** (mod, ligado por padrão): tira o cintilado colorido das texturas, que a TV do PS1 escondia.
- **Medidor de desempenho** no F10, igual ao dos outros ports Otavix.
- **Fluidez 50 FPS** e **Movimento suave** (mods, na página Mods do launcher).
- Texturas com filtro bilinear e mipmaps.
- O gerador não falha mais quando o launcher lê o log da etapa ao mesmo tempo.
### en
- **Controller recognised on a new PC:** on a PC that had never run the game, the controller was ignored and only the keyboard worked. Player 1 now uses the first connected controller, and the keyboard keeps working alongside.
- **TV colour** (mod, on by default): no more coloured texture shimmer, which the PS1's TV used to hide.
- **Performance overlay** on F10, the same as in the other Otavix ports.
- **50 FPS fluidity** and **smooth motion** (mods, on the launcher's Mods page).
- Bilinear, mipmapped textures.
- The generator no longer fails while the launcher reads its step log.
