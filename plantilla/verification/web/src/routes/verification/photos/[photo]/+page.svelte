<script lang="ts">
	import { afterNavigate, goto, invalidate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/client.js';
	import FailureText from '#lib/components/FailureText.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { Camera, type CameraStatus } from '#lib/verification/camera.svelte.js';
	import { photoText } from '#lib/verification/labels.js';
	import { encode, upload } from '#lib/verification/photo.js';
	import { SHOTS } from '#lib/verification/verified.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const camera = new Camera();
	const task = new Task();
	const shot = $derived(SHOTS[data.photo]);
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

	// The page stays from one photo to the next.
	afterNavigate(() => (taken = false));

	function take() {
		if (!canvas) return;
		camera.take(canvas, shot.ratio);
		taken = true;
	}

	async function send() {
		const picture = canvas;
		if (!picture) return;
		const path = { verification_id: data.id, photo: data.photo };
		const sent = await task.run(async () =>
			api.PUT('/api/verifications/{verification_id}/photos/{photo}', {
				params: { path },
				...upload(await encode(picture))
			})
		);
		if (!sent) return;
		await invalidate('app:verification');
		const next = data.open?.missing.at(0);
		await goto(
			next ? resolve('/verification/photos/[photo]', { photo: next }) : resolve('/verification')
		);
	}
</script>

<svelte:head>
	<title>{photoText[data.photo]()}</title>
</svelte:head>

<main class="mx-auto flex max-w-xl flex-col gap-4 px-4 py-6">
	<h1 class="text-2xl font-semibold">{photoText[data.photo]()}</h1>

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
			<button class="btn-primary flex-1" type="button" disabled={task.busy} onclick={send}>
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

	<p><a class="link-text" href={resolve('/verification')}>{m.verification_back()}</a></p>
</main>
