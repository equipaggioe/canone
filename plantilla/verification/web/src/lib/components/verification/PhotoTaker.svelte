<script lang="ts">
	import type { components } from '#lib/api/schema.js';
	import FailureText from '#lib/components/FailureText.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { Camera, type CameraStatus } from '#lib/verification/camera.svelte.js';
	import { encode } from '#lib/verification/photo.js';
	import { SHOTS } from '#lib/verification/verified.js';

	let {
		photo,
		send,
		onsent,
		oncamera
	}: {
		photo: components['schemas']['IdentityPhoto'];
		/** Gives the photo to the server. */
		send: (picture: Blob) => Promise<unknown>;
		onsent: () => void;
		/** Tells what the camera shows, and null while it does not. */
		oncamera?: (track: MediaStreamTrack | null) => void;
	} = $props();

	const camera = new Camera();
	const task = new Task();
	const shot = $derived(SHOTS[photo]);
	// Two photos in a row with the same camera do not close it: some browsers ask again.
	const facing = $derived(shot.facing);
	let canvas = $state<HTMLCanvasElement>();
	let taken = $state(false);

	// What the camera says no longer matters once the photo is taken.
	const status = $derived(taken ? 'open' : camera.status);

	const trouble: Record<Exclude<CameraStatus, 'opening' | 'open'>, () => string> = {
		denied: m.camera_denied,
		missing: m.camera_missing,
		busy: m.camera_busy,
		unsupported: m.camera_unsupported,
		failed: m.camera_failed
	};

	$effect(() => oncamera?.(camera.track));

	function take() {
		if (!canvas) return;
		camera.take(canvas, shot.ratio);
		taken = true;
	}

	async function keep() {
		const picture = canvas;
		if (!picture) return;
		if (await task.run(async () => send(await encode(picture)))) onsent();
	}

	/** Shows the camera again, for another photo. */
	export function reset() {
		taken = false;
	}
</script>

{#if status !== 'open' && status !== 'opening'}
	<div class="card flex flex-col gap-4" role="alert">
		<p>{trouble[status]()}</p>
		{#if status !== 'unsupported'}
			<button class="btn-primary" type="button" onclick={() => camera.retry()}>
				{m.camera_retry()}
			</button>
		{/if}
	</div>
{/if}

<!-- What the box shows is the photo: the guide leaves a margin around the document. -->
<div
	class={[
		'relative mx-auto w-[min(100%,calc(65dvh*var(--ratio)))] overflow-hidden rounded-2xl bg-surface-container-highest',
		status !== 'open' && status !== 'opening' && 'hidden'
	]}
	style:--ratio={shot.ratio}
	style:aspect-ratio={shot.ratio}
>
	<video
		class={['absolute inset-0 h-full w-full object-cover', facing === 'user' && '-scale-x-100']}
		playsinline
		muted
		aria-label={m.camera_view()}
		{@attach camera.show(facing)}
	></video>
	<div class="absolute inset-0 flex items-center justify-center" aria-hidden="true">
		<div
			class={[
				'border-4 border-on-inverse-surface outline-2 outline-inverse-surface',
				shot.guide.oval ? 'h-[84%] rounded-[50%]' : 'w-[88%] rounded-xl'
			]}
			style:aspect-ratio={shot.guide.ratio}
		></div>
	</div>
	<div class={['absolute inset-0', !taken && 'hidden']} role="img" aria-label={m.camera_taken()}>
		<canvas class="h-full w-full" bind:this={canvas}></canvas>
	</div>
</div>

<p role="status">
	{#if status === 'opening'}
		{m.camera_opening()}
	{:else if taken}
		{shot.guide.oval ? m.camera_check_face() : m.camera_check_document()}
	{:else if status === 'open'}
		{shot.guide.oval ? m.camera_place_face() : m.camera_place_document()}
	{/if}
</p>

{#if taken}
	<div class="flex flex-wrap gap-3">
		<button class="btn-primary flex-1" type="button" disabled={task.busy} onclick={keep}>
			{task.busy ? m.camera_sending() : m.camera_use()}
		</button>
		<button
			class="btn-secondary flex-1"
			type="button"
			disabled={task.busy}
			onclick={() => (taken = false)}
		>
			{m.camera_repeat()}
		</button>
	</div>
{:else if status === 'open'}
	<button class="btn-primary" type="button" onclick={take}>{m.verification_take()}</button>
{/if}
<FailureText failure={task.failure} />
