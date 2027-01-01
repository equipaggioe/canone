<script lang="ts">
	import { onDestroy } from 'svelte';
	import { resolve } from '$app/paths';
	import { api, body } from '#lib/api/client.js';
	import type { components } from '#lib/api/schema.js';
	import { reasonText } from '#lib/call/reasons.js';
	import { VideoCall } from '#lib/call/video-call.svelte.js';
	import CallView from '#lib/components/call/CallView.svelte';
	import FailureText from '#lib/components/FailureText.svelte';
	import Review from '#lib/components/verification/Review.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { photoText } from '#lib/verification/labels.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// Asked for again without invalidate(): a load that fails would take the call off the page.
	let current = $derived(data.call);
	let verification = $derived(data.verification);
	let call = $state.raw<VideoCall | null>(null);
	const params = $derived({ path: { call_id: data.call.id } });
	const talking = $derived(call !== null && !call.over);
	const asked = $derived(verification?.photos.find((item) => item.photo === current.asked)?.photo);
	const starting = new Task();
	const looking = new Task();
	const asking = new Task();
	const hanging = new Task();

	onDestroy(() => call?.close());

	function look() {
		return looking.run(async () => {
			const fresh = await body(api.GET('/api/video-calls/{call_id}', { params }));
			// The two at once: the photo that came opens by itself.
			const reviewed = fresh.answeredAt === current.answeredAt ? verification : await review();
			current = fresh;
			verification = reviewed;
		});
	}

	async function review() {
		if (!verification) return null;
		const path = { verification_id: verification.id };
		return body(api.GET('/api/verifications/{verification_id}', { params: { path } }));
	}

	async function start() {
		if (!call) return;
		if (await starting.run(call.start.bind(call))) return;
		// Another person attends it, or it ended: the page shows it.
		await look();
		call = null;
	}

	function enter() {
		hanging.failure = null;
		call = new VideoCall(
			'host',
			() => body(api.POST('/api/video-calls/{call_id}/attendance', { params })),
			() => void look()
		);
		return start();
	}

	async function ask(photo: components['schemas']['IdentityPhoto']) {
		const sent = await asking.run(() =>
			api.PUT('/api/video-calls/{call_id}/asked', { params, body: { photo } })
		);
		if (sent) call?.notify();
		await look();
	}

	async function hangUp() {
		// The camera goes off at once, whatever the server answers.
		call?.close();
		await hanging.run(() => api.POST('/api/video-calls/{call_id}/end', { params }));
		await look();
	}
</script>

<svelte:head>
	<title>{m.call_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-6">
	<!-- During the call, whoever wants to leave hangs up. -->
	{#if !call?.local}
		<p><a class="link-text" href={resolve('/video-calls')}>{m.call_to_queue()}</a></p>
	{/if}
	<h1 class="text-2xl font-semibold">{m.call_title()} · {reasonText[current.reason]()}</h1>

	<div class="grid items-start gap-6 lg:grid-cols-2">
		<div class="flex flex-col gap-4 lg:sticky lg:top-4">
			{#if call}
				<CallView {call} waiting={m.call_waiting()} onstart={start} onhangup={hangUp} />
			{/if}
			{#if asked && talking}
				<p class="card" role="status">
					{current.answeredAt
						? m.call_photo_came({ photo: photoText[asked]() })
						: m.call_photo_waiting({ photo: photoText[asked]() })}
				</p>
			{/if}
			<FailureText failure={asking.failure} />

			{#if !talking && call?.status !== 'ended'}
				<div class="card flex flex-col gap-3">
					{#if current.status === 'ended'}
						<p>{m.call_ended()}</p>
					{:else}
						<p>{m.call_attend_why()}</p>
						<button class="btn-primary" type="button" onclick={enter}>
							{call ? m.call_attend_again() : m.call_attend()}
						</button>
						{#if starting.failure}
							<!-- Who attends a call is the usual reason of a refusal. -->
							{#if current.attendedBy}
								<p class="font-semibold text-error" role="alert">{m.call_taken()}</p>
							{:else}
								<FailureText failure={starting.failure} />
							{/if}
						{/if}
					{/if}
				</div>
			{:else if hanging.failure}
				<div class="card flex flex-col gap-3">
					<FailureText failure={hanging.failure} />
					<button class="btn-primary" type="button" onclick={enter}>
						{m.call_attend_again()}
					</button>
				</div>
			{/if}
		</div>

		{#if verification}
			<Review
				{verification}
				method={call ? 'video_call' : undefined}
				ask={talking ? ask : undefined}
				arrived={talking && current.answeredAt ? asked : undefined}
				onchange={() => looking.run(async () => (verification = await review()))}
			/>
		{/if}
	</div>
</main>
