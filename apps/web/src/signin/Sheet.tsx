// Loaded on the first "Sign in" only, so the shared screen (@labouffe/ui, motion, its icons and stylesheet) stays
// out of the map's initial bundle.
// labouffe's typeface, served from Maps itself (no third-party font request). The screen uses weights 400, 500,
// 700 and 900; the family stops at 800, which renders 900.
import '@fontsource/plus-jakarta-sans/400.css';
import '@fontsource/plus-jakarta-sans/500.css';
import '@fontsource/plus-jakarta-sans/700.css';
import '@fontsource/plus-jakarta-sans/800.css';
import '@labouffe/ui/labouffe-ui.css';
export {SignInSheet as default} from '@labouffe/ui';
