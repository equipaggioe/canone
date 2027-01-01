<script lang="ts">
	import { afterNavigate, goto, invalidate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/client.js';
	import PhotoTaker from '#lib/components/verification/PhotoTaker.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { photoText } from '#lib/verification/labels.js';
	import { upload } from '#lib/verification/photo.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let taker: PhotoTaker;

	// The page stays from one photo to the next.
	afterNavigate(() => taker.reset());

	function send(picture: Blob) {
		const path = { verification_id: data.id, photo: data.photo };
		return api.PUT('/api/verifications/{verification_id}/photos/{photo}', {
			params: { path },
			...upload(picture)
		});
	}

	async function next() {
		await invalidate('app:verification');
		const missing = data.open?.missing.at(0);
		await goto(
			missing
				? resolve('/verification/photos/[photo]', { photo: missing })
				: resolve('/verification')
		);
	}
</script>

<svelte:head>
	<title>{photoText[data.photo]()}</title>
</svelte:head>

<main class="mx-auto flex max-w-xl flex-col gap-4 px-4 py-6">
	<h1 class="text-2xl font-semibold">{photoText[data.photo]()}</h1>

	<PhotoTaker bind:this={taker} photo={data.photo} {send} onsent={next} />

	<p><a class="link-text" href={resolve('/verification')}>{m.verification_back()}</a></p>
</main>
