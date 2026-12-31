<script lang="ts">
	import { page } from '$app/state';
	import { m } from '#lib/paraglide/messages.js';
</script>

<svelte:head>
	<title>{m.error_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-xl flex-col gap-4 px-4 py-16">
	<h1 class="text-2xl font-semibold">{m.error_title()}</h1>
	<p>{page.status === 404 ? m.error_not_found() : page.error?.message}</p>
	{#if page.error?.traceId}
		<p class="text-sm text-on-surface-variant">
			{m.error_trace({ traceId: page.error.traceId })}
		</p>
	{/if}
</main>
