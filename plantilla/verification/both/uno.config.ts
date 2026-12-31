import { defineConfig, presetWind4 } from 'unocss';
import { colors, colorsCss } from './src/lib/colors';

export default defineConfig({
	presets: [presetWind4({ preflights: { reset: true } })],
	separators: [':'],
	theme: { colors },
	preflights: [{ getCSS: () => colorsCss }],
	shortcuts: {
		btn: 'inline-flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-xl px-5 py-2 text-center font-semibold disabled:cursor-wait disabled:opacity-60',
		'btn-primary': 'btn bg-primary text-on-primary',
		'btn-secondary': 'btn border border-outline bg-surface-container-lowest text-on-surface',
		card: 'rounded-2xl border border-outline-variant bg-surface-container-low p-5',
		field: 'min-h-12 rounded-lg border border-outline bg-surface px-3 py-2',
		choice: 'flex min-h-12 cursor-pointer items-center gap-3',
		'link-text': 'inline-flex min-h-12 items-center font-semibold text-primary underline'
	}
});
