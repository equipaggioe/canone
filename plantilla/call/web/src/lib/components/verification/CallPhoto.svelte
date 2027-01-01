<script lang="ts">
	import { onDestroy, tick } from 'svelte';
	import { api } from '#lib/api/client.js';
	import type { components } from '#lib/api/schema.js';
	import type { VideoCall } from '#lib/call/video-call.svelte.js';
	import PhotoTaker from '#lib/components/verification/PhotoTaker.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { photoText } from '#lib/verification/labels.js';
	import { upload } from '#lib/verification/photo.js';

	let {
		call,
		id,
		photo,
		onsent
	}: {
		call: VideoCall;
		id: string;
		photo: string;
		onsent: () => void;
	} = $props();

	/** Whether its camera is on the page. */
	let taking = $state(false);
	const names = Object.keys(photoText) as components['schemas']['IdentityPhoto'][];
	const known = $derived(names.find((item) => item === photo));

	onDestroy(close);

	/** The call gets its camera back, once the one of the photo is off. */
	function close() {
		if (!taking) return;
		taking = false;
		void tick().then(() => call.reclaim());
	}

	async function open() {
		// A phone opens one camera at a time.
		await call.release();
		taking = true;
	}

	async function send(picture: Blob) {
		const params = { path: { call_id: id, photo } };
		await api.PUT('/api/video-calls/{call_id}/photos/{photo}', { params, ...upload(picture) });
	}
</script>

{#if known}
	<section class="card flex flex-col gap-4" aria-labelledby="asked">
		<h2 id="asked" class="text-lg font-semibold" role="alert">
			{m.call_photo_asked({ photo: photoText[known]() })}
		</h2>
		{#if taking}
			<p>{m.call_photo_seen()}</p>
			<PhotoTaker
				photo={known}
				{send}
				onsent={() => {
					close();
					onsent();
				}}
				oncamera={(track) => void call.lend(track)}
			/>
			<button class="btn-secondary" type="button" onclick={close}>
				{m.call_photo_cancel()}
			</button>
		{:else}
			<button class="btn-primary" type="button" onclick={open}>{m.call_photo_take()}</button>
		{/if}
	</section>
{/if}
