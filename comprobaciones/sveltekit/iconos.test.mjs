// comprobaciones/sveltekit.md: presetIcons carga sola una colección instalada, salvo con
// VSCODE_CWD en el entorno, como en una terminal de VS Code: ahí deja el icono vacío, salvo que
// uno.config.ts la declare en collections.
import assert from 'node:assert/strict';
import { mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { test } from 'node:test';
import UnoCSS from 'unocss/vite';
import { build } from 'vite';

const COLECCION =
	'collections: { lucide: () => import("@iconify-json/lucide/icons.json").then((m) => m.default) }';

async function construir(nombre, opciones, vscode) {
	// presetIcons lee VSCODE_CWD al armar su cargador: se pone o se quita solo para este build.
	if (vscode) process.env.VSCODE_CWD = '/vscode';
	else delete process.env.VSCODE_CWD;
	const raiz = join(import.meta.dirname, '.casos', nombre);
	await rm(raiz, { recursive: true, force: true });
	await mkdir(raiz, { recursive: true });
	await writeFile(join(raiz, 'index.html'), '<div class="i-lucide-house"></div><script type="module" src="/main.js"></script>');
	await writeFile(join(raiz, 'main.js'), 'import "virtual:uno.css"');
	await writeFile(
		join(raiz, 'uno.config.ts'),
		`import { defineConfig, presetIcons } from "unocss"\nexport default defineConfig({ presets: [presetIcons({ ${opciones} })] })\n`
	);
	// Como en un proyecto: UnoCSS busca uno.config.ts en el directorio donde corre vite.
	const antes = process.cwd();
	process.chdir(raiz);
	try {
		await build({ root: raiz, configFile: false, logLevel: 'silent', plugins: [UnoCSS()] });
	} finally {
		process.chdir(antes);
	}
	const salida = join(raiz, 'dist', 'assets');
	const css = (await readdir(salida)).find((archivo) => archivo.endsWith('.css'));
	return /\.i-lucide-house\{[^}]*svg/.test(css ? await readFile(join(salida, css), 'utf8') : '');
}

test('sin collections, el icono sale', async () => {
	assert.equal(await construir('sola', '', false), true);
});

test('sin collections y con VSCODE_CWD, el icono sale vacío', async () => {
	assert.equal(await construir('vscode', '', true), false);
});

test('con collections y con VSCODE_CWD, el icono sale', async () => {
	assert.equal(await construir('declarada', COLECCION, true), true);
});
