# Tradução Professor Layton NWS

🌐 **Site:** https://lfguerino.github.io/traducao-pt-br-professor-layton-new-world-steam/

Tradução de fã para **português do Brasil** do jogo **Professor Layton and the New World of Steam** (versão Steam, PC).

> Projeto não oficial, sem vínculo com a LEVEL-5. Você precisa ter o jogo original.
> Nenhum arquivo do jogo é distribuído aqui, só a tradução.

## Download e instalação

1. Baixe o instalador na página de [**Releases**](../../releases/latest):
   `Instalar_Traducao_Professor_Layton_NWS_v0.9-beta.exe`
2. Feche o jogo e execute o instalador. Ele encontra a pasta do jogo na Steam sozinho, mas você pode escolher outra.
3. Abra o jogo e, nas opções, deixe o idioma em **English (US)**.

Para remover, use **Configurações → Aplicativos instalados** do Windows ou o arquivo
`Desinstalar_Traducao_Professor_Layton_NWS.exe`, que fica na pasta do jogo. O jogo volta ao inglês original.

Opções de linha de comando do instalador:

| Comando | Efeito |
|---|---|
| `Instalar_...exe /silent [pasta]` | instala sem janelas |
| `Instalar_...exe /uninstall [pasta] [/silent]` | remove a tradução |

> O Windows SmartScreen pode avisar que o programa é de um "editor desconhecido", porque o instalador não tem assinatura digital.
> Clique em **Mais informações → Executar assim mesmo**.

## O que está traduzido

Cerca de **96% de todas as palavras do jogo** (134.736 de 140.434). O que falta são só os créditos e a licença de software, mantidos em inglês de propósito.

| Parte | Situação |
|---|---|
| História, diálogos e cutscenes | ✅ |
| Todos os enigmas: enunciados, dicas e respostas | ✅ |
| Conversas com personagens (NPCs) | ✅ |
| Casos de dedução (fotos × fatos): cards e balões | ✅ |
| Menus, opções, tutoriais e telas de ajuda | ✅ |
| Imagens com texto: tela de título, CORRETO/INCORRETO, ENIGMA RESOLVIDO!, AH, NÃO..., PISTAS CONECTADAS, banner ENIGMA, telas do fim do capítulo 1 | ✅ |
| Nomes próprios (personagens, robôs, lugares) | mantidos no original |
| Créditos e licenças | mantidos no original |

Convenções de tradução: veja o [GLOSSARIO.md](GLOSSARIO.md).

### Avisos

- **Use o idioma English (US).** English (UK) também mostra os textos em português, mas as telas do fim do capítulo 1 ficam em inglês, porque para economizar ~120 MB elas só foram geradas para US.
- **Atualizações do jogo** podem desativar a tradução, e nesse caso o jogo simplesmente volta ao inglês. O instalador confere a versão e avisa se ela for diferente da testada.
- Versão **beta**: se achar texto em inglês, erro de tradução ou texto cortado, abra uma [issue](../../issues) com a frase e onde ela aparece.

## Como funciona

O jogo usa Unreal Engine 5.6, com arquivos IoStore (`.utoc`/`.ucas`) sem criptografia. A tradução é um mod
(`zzz_PTBR_P.pak/.utoc/.ucas`) colocado em `L5LT_UE/Content/Paks/~mods/`. O jogo carrega esse mod por cima dos arquivos originais.

- **Textos:** todos ficam na tabela `DA_TextMaster`. A tradução substitui as colunas `en_US` e `en_GB`, e as tags de formatação (`<color_red_01>…</>`, `{0}` etc.) são validadas no build.
- **Imagens com texto:** são texturas (DXT5, BC7 ou BGRA). Os scripts geram a versão em português e regravam a textura no mesmo formato. Só os blocos alterados são recodificados.

## Gerar a partir do código-fonte

Requisitos:

- Windows com Git Bash
- Python 3 com `pillow`, `numpy` e `texture2ddecoder` (`pip install pillow numpy texture2ddecoder`)
- [retoc](https://github.com/trumank/retoc) (`retoc.exe`) na pasta raiz do jogo
- Para o instalador: o `csc.exe` do .NET Framework 4, que já vem no Windows

Coloque esta pasta dentro da pasta do jogo com o nome `_traducao_ptbr` e rode:

```sh
./build.sh                          # extrai os originais, aplica a tradução, empacota e instala em ~mods
python faltando.py                  # auditoria: precisa mostrar "0 textos com palavras sem tradução"
installer/build_installer.sh 0.9-beta   # gera release/Instalar_..._v0.9-beta.exe
```

### Estrutura

| Arquivo / pasta | Conteúdo |
|---|---|
| `pt_br_*.json` | traduções no formato `{ "Id do texto": "texto em português" }`, separadas por categoria (história, enigmas, NPCs, interface…) |
| `GLOSSARIO.md` | termos e convenções adotados |
| `build.sh` | build completo do mod |
| `build_mod.py`, `textmaster.py` | leitura e escrita da tabela `DA_TextMaster` |
| `tex.py` | exportação e importação de texturas DXT5/BC7/BGRA (inclui codificador BC7 próprio) |
| `make_title_images.py`, `make_result_images.py`, `make_event_images.py` | geram as imagens traduzidas (`imagens/novas/`) |
| `faltando.py`, `status.py`, `cats.py` | auditoria e estatísticas da tradução |
| `rewrap.py` | reajusta as quebras de linha de textos longos |
| `installer/` | instalador gráfico (C# WinForms) |
| `docs/` | landing page publicada no GitHub Pages |
| `fontes/` | fonte Luckiest Guy (licença Apache 2.0, ver `fontes/LuckiestGuy-LICENSE.txt`) |

## Créditos

- Tradução: **lfguerino**
- Ferramenta de containers: [retoc](https://github.com/trumank/retoc)
- Fonte Luckiest Guy: Astigmatic (Apache 2.0)

*Professor Layton and the New World of Steam* © LEVEL-5 Inc. Todos os direitos do jogo pertencem aos seus donos.
