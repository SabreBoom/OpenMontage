import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

// All fonts are SIL OFL 1.1 (Google Fonts repo); Noto Color Emoji is OFL 1.1. Bundled so renders never depend on the machine.
const fam = (family: string, file: string, weight = "100 900", style = "normal") =>
  loadFont({ family, url: staticFile(`fonts/${file}`), format: "truetype", weight, style });

fam("V3 Fraunces", "Fraunces.ttf", "100 900");
fam("V3 Fraunces", "Fraunces-Italic.ttf", "100 900", "italic");
fam("V3 SpaceGrotesk", "SpaceGrotesk.ttf", "300 700");
fam("V3 DMSans", "DMSans.ttf", "100 1000");
fam("V3 Nunito", "Nunito.ttf", "200 1000");
fam("V3 JetBrains", "JetBrainsMono.ttf", "100 800");
fam("V3 Sora", "Sora.ttf", "100 800");
fam("V3 Emoji", "NotoColorEmoji.ttf", "400");

export const EMOJI = "'V3 Emoji'";
