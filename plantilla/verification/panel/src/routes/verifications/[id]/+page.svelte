<script lang="ts">
	import { goto, invalidate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Review from '#lib/components/verification/Review.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head>
	<title>{m.verification_review_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-10">
	<p><a class="link-text" href={resolve('/verifications')}>{m.verification_to_queue()}</a></p>
	<h1 class="text-2xl font-semibold">{m.verification_review_title()}</h1>
	<Review
		verification={data.verification}
		onchange={(decided) =>
			decided ? goto(resolve('/verifications')) : invalidate('app:verification')}
	/>
</main>
