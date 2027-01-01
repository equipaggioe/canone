<script lang="ts">
	import { onDestroy } from 'svelte';
	import { resolve } from '$app/paths';
	import { api, body } from '#lib/api/client.js';
	import { REASONS } from '#lib/call/reasons.js';
	import { VideoCall } from '#lib/call/video-call.svelte.js';
	import CallView from '#lib/components/call/CallView.svelte';
	import FailureText from '#lib/components/FailureText.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// How often the page asks whether somebody attends, for whoever found nobody.
	const again = 20_000;

	const reason = $derived(REASONS[data.reason]);
	// Asked for again without invalidate(): a load that fails would take the call off the page.
	let current = $derived(data.current);
	let available = $derived(data.available);
	let call = $state.raw<VideoCall | null>(null);
	const asked = $derived(reason.Photo ? (current?.asked ?? null) : null);
	let id = $state('');
	const starting = new Task();
	const looking = new Task();
	const hanging = new Task();

	onDestroy(() => call?.close());

	$effect(() => {
		if (call || current || available) return;
		const timer = setInterval(look, again);
		return () => clearInterval(timer);
	});

	function look() {
		return looking.run(async () => {
			const query = { reason: data.reason };
			const [own, attended] = await Promise.all([
				body(api.GET('/api/video-calls/current')),
				body(api.GET('/api/video-calls/availability', { params: { query } }))
			]);
			current = own.videoCall;
			available = attended.available;
		});
	}

	async function start() {
		if (!call) return;
		if (await starting.run(call.start.bind(call))) return;
		// The server says why: nobody attends any more, or the call ended.
		if ((await look()) && !current) id = '';
		call = null;
	}

	function enter() {
		// The id stays the same while the server did not say what became of it.
		id = current?.id ?? (id || crypto.randomUUID());
		const params = { path: { call_id: id } };
		const wanted = { reason: data.reason, subjectId: data.subject };
		hanging.failure = null;
		call = new VideoCall(
			'guest',
			async () => {
				await api.PUT('/api/video-calls/{call_id}', { params, body: wanted });
				return body(api.POST('/api/video-calls/{call_id}/key', { params }));
			},
			() => void look()
		);
		return start();
	}

	async function hangUp() {
		// The camera goes off at once, whatever the server answers.
		call?.close();
		const params = { path: { call_id: id } };
		await hanging.run(() => api.POST('/api/video-calls/{call_id}/end', { params }));
		await look();
	}
</script>

<svelte:head>
	<title>{reason.title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-xl flex-col gap-6 px-4 py-6">
	<h1 class="text-2xl font-semibold">{reason.title()}</h1>

	{#if call}
		<!-- First: in a phone, its camera and its button stay in sight. -->
		{#if !call.over && call.local && asked && reason.Photo}
			{@const Photo = reason.Photo}
			{#key asked}
				<Photo
					{call}
					{id}
					photo={asked}
					onsent={() => {
						call?.notify();
						void look();
					}}
				/>
			{/key}
		{/if}
		<CallView
			{call}
			waiting={m.call_waiting()}
			small={asked !== null}
			onstart={start}
			onhangup={hangUp}
		/>
	{:else}
		<p>{reason.about()}</p>
		{#if !current && !available}
			<div class="card flex flex-col gap-2" role="status">
				<h2 class="font-semibold">{m.call_nobody()}</h2>
				<p>{reason.hours()}</p>
			</div>
		{/if}
	{/if}

	{#if !call || call.over}
		<FailureText failure={hanging.failure ?? (current || available ? starting.failure : null)} />
		<!-- A call that somebody ended does not come back; a new one starts from the page before. -->
		{#if call ? call.status !== 'ended' || hanging.failure : current || available}
			<button class="btn-primary" type="button" onclick={enter}>
				{current || call ? m.call_resume() : m.call_start()}
			</button>
		{/if}
	{/if}
	<!-- During the call, whoever wants to leave hangs up. -->
	{#if !call?.local}
		<p><a class="link-text" href={resolve(reason.back)}>{m.call_back()}</a></p>
	{/if}
</main>
