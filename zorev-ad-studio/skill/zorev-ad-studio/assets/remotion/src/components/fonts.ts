import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

// ZOREV's own type (zorev.org theme): Cormorant for headings, Instrument Sans for body copy.
// Bundled locally (SIL Open Font License, from Google Fonts) so renders never depend on the network.
const face = (family: string, file: string, weight: string, style: "normal" | "italic" = "normal") =>
  loadFont({ family, url: staticFile(`fonts/${file}`), weight, style, format: "woff2" });

face("ZOREV Sans", "InstrumentSans-500.woff2", "500");
face("ZOREV Sans", "InstrumentSans-600.woff2", "600");
face("ZOREV Sans", "InstrumentSans-700.woff2", "700");
face("ZOREV Serif", "Cormorant-500.woff2", "500");
face("ZOREV Serif", "Cormorant-600.woff2", "600");
face("ZOREV Serif Italic", "Cormorant-500-italic.woff2", "500", "italic");

export const sans = "'ZOREV Sans', 'Inter', sans-serif";
export const serif = "'ZOREV Serif', serif";
export const serifItalic = "'ZOREV Serif Italic', serif";
export const emoji = "'Noto Color Emoji'";
