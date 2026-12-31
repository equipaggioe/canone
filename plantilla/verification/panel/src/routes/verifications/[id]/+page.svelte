<script lang="ts">
	import { goto, invalidate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/client.js';
	import type { components } from '#lib/api/schema.js';
	import DecisionForm from '#lib/components/verification/DecisionForm.svelte';
	import Person from '#lib/components/verification/Person.svelte';
	import Photo from '#lib/components/verification/Photo.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { countryName, day, documentText, moment } from '#lib/verification/labels.js';
	import { methodText, statusText, statuses } from '#lib/verification/states.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const verification = $derived(data.verification);
	const status = $derived(statuses.find((item) => item === verification.status));
	// The face goes first, beside the document it is compared with.
	const photos = $derived(
		verification.photos.toSorted(
			(one, other) => Number(other.photo === 'face') - Number(one.photo === 'face')
		)
	);
	const task = new Task();

	async function decide(body: components['schemas']['DecisionPut']) {
		const path = { verification_id: verification.id };
		const decided = await task.run(() =>
			api.PUT('/api/verifications/{verification_id}/decision', { params: { path }, body })
		);
		if (decided) await goto(resolve('/verifications'));
		// Another person decided, or the photos changed: the page shows it.
		else await invalidate('app:verification');
	}
</script>

<svelte:head>
	<title>{m.verification_review_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-10">
	<p><a class="link-text" href={resolve('/verifications')}>{m.verification_to_queue()}</a></p>
	<h1 class="text-2xl font-semibold">{m.verification_review_title()}</h1>

	<dl class="card grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
		<dt class="font-semibold">{m.verification_person()}</dt>
		<dd><Person accountId={verification.accountId} /></dd>
		<dt class="font-semibold">{m.verification_document_label()}</dt>
		<dd>{documentText[verification.document]()} · {countryName(verification.country)}</dd>
		<dt class="font-semibold">{m.verification_status_label()}</dt>
		<dd>{status && statusText[status]()}</dd>
		<dt class="font-semibold">{m.verification_sent_label()}</dt>
		<dd>{moment(verification.submittedAt)}</dd>
		<dt class="font-semibold">{m.verification_consented_label()}</dt>
		<dd>{moment(verification.consentedAt)} · {verification.notice}</dd>
		{#if verification.decidedAt}
			<dt class="font-semibold">{m.verification_decided_label()}</dt>
			<dd>{moment(verification.decidedAt)}</dd>
		{/if}
		{#if verification.method}
			<dt class="font-semibold">{m.verification_method_label()}</dt>
			<dd>{methodText[verification.method]()}</dd>
		{/if}
		{#if verification.expiresAt}
			<dt class="font-semibold">{m.verification_expires_label()}</dt>
			<dd>{day(verification.expiresAt)}</dd>
		{/if}
		{#if verification.reason}
			<dt class="font-semibold">{m.verification_reason_label()}</dt>
			<dd class="wrap-anywhere">{verification.reason}</dd>
		{/if}
	</dl>

	<section class="flex flex-col gap-3" aria-labelledby="photos">
		<h2 id="photos" class="text-lg font-semibold">{m.verification_photos()}</h2>
		{#if photos.length === 0}
			<p>{m.verification_photos_gone()}</p>
		{:else}
			<ul class="grid items-start gap-3 md:grid-cols-2">
				{#each photos as photo (photo.id)}
					<Photo id={verification.id} {photo} />
				{/each}
			</ul>
		{/if}
	</section>

	{#if verification.status === 'submitted'}
		<DecisionForm
			submittedAt={verification.submittedAt}
			photos={photos.map((item) => item.photo)}
			{task}
			ondecide={decide}
		/>
	{:else if task.failure}
		<p class="font-semibold text-error" role="alert">{m.verification_already()}</p>
	{/if}
</main>
