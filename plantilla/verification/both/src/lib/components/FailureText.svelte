<script lang="ts">
	import type { Failure } from '#lib/api/problems.js';
	import { m } from '#lib/paraglide/messages.js';

	let { failure }: { failure: Failure | null } = $props();
</script>

{#if failure}
	<div role="alert">
		<p class="font-semibold text-error">{failure.text}</p>
		{#if failure.traceId}
			<p class="mt-1 text-sm text-on-surface-variant">
				{m.error_trace({ traceId: failure.traceId })}
			</p>
		{/if}
	</div>
{/if}
