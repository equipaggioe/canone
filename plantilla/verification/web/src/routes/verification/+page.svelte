<script lang="ts">
	import { invalidate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/client.js';
	import FailureText from '#lib/components/FailureText.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { day, documentText, moment, photoText } from '#lib/verification/labels.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const latest = $derived(data.latest);
	const next = $derived(latest.missing.at(0));
	const task = new Task();

	function submit() {
		return task.run(async () => {
			await api.PUT('/api/verifications/{verification_id}/submission', {
				params: { path: { verification_id: latest.id } }
			});
			await invalidate('app:verification');
		});
	}
</script>

<!-- Whoever comes back to the page sees what was decided meanwhile. -->
<svelte:document
	onvisibilitychange={() => {
		if (document.visibilityState === 'visible') void invalidate('app:verification');
	}}
/>

<svelte:head>
	<title>{m.verification_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-xl flex-col gap-6 px-4 py-10">
	<h1 class="text-2xl font-semibold">{m.verification_title()}</h1>

	{#if data.open}
		<p>{m.verification_document({ document: documentText[latest.document]() })}</p>
		{#if latest.status === 'returned'}
			<div class="card">
				<h2 class="font-semibold">{m.verification_returned()}</h2>
				<p class="wrap-anywhere">{latest.reason}</p>
			</div>
		{/if}
		{#if data.photos.length === 0}
			<p>{m.verification_not_taken()}</p>
		{:else}
			<ul class="flex flex-col gap-3">
				{#each data.photos as photo (photo)}
					{@const missing = latest.missing.includes(photo)}
					<li class="card flex flex-wrap items-center justify-between gap-3">
						<div>
							<p class="font-semibold">{photoText[photo]()}</p>
							<p class="text-sm text-on-surface-variant">
								{missing ? m.verification_photo_missing() : m.verification_photo_ready()}
							</p>
						</div>
						<a class="btn-secondary" href={resolve('/verification/photos/[photo]', { photo })}>
							{missing ? m.verification_take() : m.verification_repeat()}
							<span class="sr-only">{photoText[photo]()}</span>
						</a>
					</li>
				{/each}
			</ul>
			{#if next}
				<a class="btn-primary" href={resolve('/verification/photos/[photo]', { photo: next })}>
					{m.verification_continue()}
				</a>
			{:else}
				<p>{m.verification_check()}</p>
				<button class="btn-primary" type="button" disabled={task.busy} onclick={submit}>
					{m.verification_submit()}
				</button>
			{/if}
			<FailureText failure={task.failure} />
		{/if}
		<p>
			<a class="link-text" href={resolve('/verification/start')}>{m.verification_change()}</a>
		</p>
	{:else}
		<div class="card flex flex-col gap-2" role="status">
			{#if latest.status === 'submitted'}
				<h2 class="font-semibold">{m.verification_submitted()}</h2>
				<p>
					{m.verification_submitted_at({ date: moment(latest.submittedAt ?? latest.createdAt) })}
				</p>
				<p>{m.verification_come_back()}</p>
			{:else if latest.status === 'rejected'}
				<h2 class="font-semibold">{m.verification_rejected()}</h2>
				<p class="wrap-anywhere">{latest.reason}</p>
			{:else if data.approved}
				<h2 class="font-semibold">{m.verification_approved()}</h2>
				{#if data.approved.expiresAt}
					<p>{m.verification_until({ date: day(data.approved.expiresAt) })}</p>
				{/if}
			{:else}
				<h2 class="font-semibold">{m.verification_expired()}</h2>
			{/if}
		</div>
		{#if latest.status !== 'submitted'}
			<a
				class={data.approved ? 'btn-secondary' : 'btn-primary'}
				href={resolve('/verification/start')}
			>
				{m.verification_again()}
			</a>
		{/if}
	{/if}

	<!-- sveltekit.md, «Videollamada»: a product without calls takes this out. -->
	{#if latest.status === 'submitted'}
		<div class="card flex flex-col gap-3">
			<p>{m.call_offer()}</p>
			<a
				class="btn-secondary"
				href={resolve('/call/[reason]/[[subject]]', {
					reason: 'verification',
					subject: latest.id
				})}
			>
				{m.call_offer_link()}
			</a>
		</div>
	{/if}

	{#if data.approved && latest.status !== 'approved'}
		<p>
			{data.approved.expiresAt
				? m.verification_holds_until({ date: day(data.approved.expiresAt) })
				: m.verification_holds()}
		</p>
	{/if}
</main>
