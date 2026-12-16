#!/bin/bash
# Rebuild the PT-BR mod: extract (if needed) -> apply translations -> pack -> install to Paks/~mods
set -e
G="$(cd "$(dirname "$0")/.." && pwd)"
T="$G/_traducao_ptbr"; W="$T/_build"
PAKS="$G/L5LT_UE/Content/Paks"
if [ ! -f "$W/legacy/L5LT_UE/Content/svn_data/Data/Master/DataAsset/DA_TextMaster.uexp" ]; then
  "$G/retoc.exe" to-legacy --no-shaders -f "Data/Master/DataAsset/DA_TextMaster" "$PAKS" "$W/legacy"
fi
rm -rf "$W/stage" "$W/out"; mkdir -p "$W/out"
(cd "$T" && python build_mod.py "$W/legacy" "$W/stage")
# Imagens com texto (tela de título, resultado/abertura dos enigmas, cutscene do fim do cap. 1)
UI="L5LT_UE/Content/svn_data/resources_svn"
IMGS="UI/Textures/TitleScreen/UI_Title_PressAnyButton_en:UI_Title_PressAnyButton_en
UI/Textures/TitleScreen/UI_Title_PressAnyButton_gb:UI_Title_PressAnyButton_en
UI/Textures/TitleScreen/UI_Title_PressAnyButton:UI_Title_PressAnyButton
UI/Textures/TitleScreen/UI_Title_copyright:UI_Title_copyright
UI/Textures/QuizCorrect/Nazo_ResultFrame_CORRECT_en:Nazo_ResultFrame_CORRECT_en
UI/Textures/QuizCorrect/Nazo_ResultFrame_CORRECT_en_gb:Nazo_ResultFrame_CORRECT_en
UI/Textures/QuizCorrect/Nazo_ResultFrame_INCORRECT_en:Nazo_ResultFrame_INCORRECT_en
UI/Textures/QuizCorrect/Nazo_ResultFrame_INCORRECT_en_gb:Nazo_ResultFrame_INCORRECT_en
Demo/nazo_result/BG_Widget/Texture/Telop/nazo_result_Telop_Correct_en:nazo_result_Telop_Correct_en
Demo/nazo_result/BG_Widget/Texture/Telop/nazo_result_Telop_Correct_en_gb:nazo_result_Telop_Correct_en
Demo/nazo_result/BG_Widget/Texture/Telop/nazo_result_Telop_Incorrect_en:nazo_result_Telop_Incorrect_en
Demo/nazo_result/BG_Widget/Texture/Telop/nazo_result_Telop_Incorrect_en_gb:nazo_result_Telop_Incorrect_en
Demo/nazo_result/BG_Widget/Texture/Telop/DeductionProg_Telop_en:DeductionProg_Telop_en
Demo/nazo_result/BG_Widget/Texture/Telop/DeductionProg_Telop_en_gb:DeductionProg_Telop_en
UI/Textures/QuizOpening/UI_NazoStart_TextPUZZLE_en:UI_NazoStart_TextPUZZLE_en
UI/Textures/QuizOpening/UI_NazoStart_TextPUZZLE_en_gb:UI_NazoStart_TextPUZZLE_en
UI/Textures/event/EV_29_003000/en/UI_EV_29_003000_en_fhd_01:UI_EV_29_003000_en_fhd_01
UI/Textures/event/EV_29_003000/en/UI_EV_29_003000_en_fhd_02:UI_EV_29_003000_en_fhd_02
UI/Textures/event/EV_29_003000/en/UI_EV_29_003000_en_4k_01:UI_EV_29_003000_en_4k_01
UI/Textures/event/EV_29_003000/en/UI_EV_29_003000_en_4k_02:UI_EV_29_003000_en_4k_02
UI/Textures/event/EV_29_003000/en/UI_EV_29_003000_en_uhd_high_01:UI_EV_29_003000_en_uhd_high_01
UI/Textures/event/EV_29_003000/en/UI_EV_29_003000_en_uhd_high_02:UI_EV_29_003000_en_uhd_high_02"
LAST=$(echo "$IMGS" | tail -1); LAST=${LAST%%:*}
if [ ! -f "$W/tex/$UI/$LAST.uexp" ]; then
  rm -rf "$W/tex"; F=""
  for l in $IMGS; do F="$F -f ${l%%:*}"; done
  "$G/retoc.exe" to-legacy --no-shaders $F "$PAKS" "$W/tex"
fi
mkdir -p "$T/imagens/orig"
for l in $IMGS; do p=${l%%:*}; n=$(basename "$p"); [ -f "$T/imagens/orig/$n.png" ] || (cd "$T" && python tex.py export "$W/tex/$UI/$p.uexp" "imagens/orig/$n.png"); done
(cd "$T" && python make_title_images.py && python make_result_images.py && python make_event_images.py)
for l in $IMGS; do
  p=${l%%:*}; img=${l##*:}; mkdir -p "$W/stage/$UI/$(dirname "$p")"
  cp "$W/tex/$UI/$p.uasset" "$W/stage/$UI/$p.uasset"
  (cd "$T" && python tex.py import "$W/tex/$UI/$p.uexp" "imagens/novas/$img.png" "$W/stage/$UI/$p.uexp")
done
"$G/retoc.exe" to-zen --version UE5_6 "$W/stage" "$W/out/zzz_PTBR_P.utoc"
mkdir -p "$PAKS/~mods"; cp "$W/out"/zzz_PTBR_P.* "$PAKS/~mods/"
ls -la "$PAKS/~mods"
