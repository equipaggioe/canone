<script lang="ts">
	import 'virtual:uno.css';
	import { reloadOnNewVersion } from '#lib/version.js';

	let { children } = $props();

	reloadOnNewVersion();
</script>

<div class="min-h-dvh bg-surface font-sans text-on-surface antialiased">
	{@render children()}
</div>
