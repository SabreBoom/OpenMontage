import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';
// All SIL Open Font License 1.1 (github.com/google/fonts). Bundled with the project, never fetched at render time.
const f = (family: string, file: string, weight = '100 900', style = 'normal') =>
  loadFont({family, url: staticFile(`fonts/${file}`), format: 'truetype', weight, style});
f('Z Bricolage', 'BricolageGrotesque.ttf', '200 800');
f('Z InstrumentSerif', 'InstrumentSerif-Regular.ttf', '400');
f('Z InstrumentSerif', 'InstrumentSerif-Italic.ttf', '400', 'italic');
f('Z Quicksand', 'Quicksand.ttf', '300 700');
f('Z Bungee', 'Bungee-Regular.ttf', '400');
f('Z Rubik', 'Rubik.ttf', '300 900');
f('Z DMMono', 'DMMono-Regular.ttf', '400');
f('Z Emoji', 'NotoColorEmoji.ttf', '400');
