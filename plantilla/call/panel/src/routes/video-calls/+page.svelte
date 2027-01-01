<script lang="ts">
	import { resolve } from '$app/paths';
	import { api, body } from '#lib/api/client.js';
	import { attendance } from '#lib/call/attending.js';
	import { reasonText } from '#lib/call/reasons.js';
	import FailureText from '#lib/components/FailureText.svelte';
	import Person from '#lib/components/verification/Person.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { moment } from '#lib/verification/labels.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// How often the page asks who waits.
	const again = 5_000;

	// Asked for again without invalidate(): a load that fails would take the list off the page.
	let calls = $derived(data.calls);
	const waiting = $derived(calls.filter((item) => item.status === 'waiting').length);
	const changing = new Task();
	const looking = new Task();

	$effect(() => {
		const timer = setInterval(look, again);
		return () => clearInterval(timer);
	});

	function look() {
		return looking.run(async () => (calls = await body(api.GET('/api/video-calls'))));
	}

	function change() {
		return changing.run(() => (attendance.on ? attendance.stop() : attendance.start()));
	}
</script>

<svelte:head>
	<title>{waiting ? m.calls_waiting_title({ count: waiting }) : m.calls_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-10">
	<h1 class="text-2xl font-semibold">{m.calls_title()}</h1>

	<div class="card flex flex-wrap items-center justify-between gap-3">
		<div role="status">
			<p>{attendance.on ? m.calls_attending() : m.calls_not_attending()}</p>
			{#if attendance.lost}
				<p class="font-semibold text-error">{m.calls_lost()}</p>
			{/if}
		</div>
		<button
			class={attendance.on ? 'btn-secondary' : 'btn-primary'}
			type="button"
			disabled={changing.busy}
			onclick={change}
		>
			{attendance.on ? m.calls_leave() : m.calls_attend()}
		</button>
	</div>
	<FailureText failure={changing.failure ?? looking.failure} />

	{#if calls.length === 0}
		<p>{m.calls_none()}</p>
	{:else}
		<ul class="flex flex-col gap-3">
			{#each calls as item (item.id)}
				<li class="card flex flex-wrap items-center justify-between gap-3">
					<div class="min-w-0">
						<p class="font-semibold"><Person accountId={item.accountId} /></p>
						<p>
							{reasonText[item.reason]()} ·
							{item.status === 'waiting' ? m.calls_waiting() : m.calls_talking()}
						</p>
						<p class="text-sm text-on-surface-variant">
							{m.calls_since({ date: moment(item.createdAt) })}
						</p>
					</div>
					<a
						class={item.status === 'waiting' ? 'btn-primary' : 'btn-secondary'}
						href={resolve('/video-calls/[id]', { id: item.id })}
					>
						{m.calls_open()}
						<span class="sr-only"><Person accountId={item.accountId} /></span>
					</a>
				</li>
			{/each}
		</ul>
	{/if}
</main>
