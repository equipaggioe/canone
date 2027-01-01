<script lang="ts">
	import { api } from '#lib/api/client.js';
	import type { components } from '#lib/api/schema.js';
	import DecisionForm from '#lib/components/verification/DecisionForm.svelte';
	import Person from '#lib/components/verification/Person.svelte';
	import Photo from '#lib/components/verification/Photo.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { countryName, day, documentText, moment } from '#lib/verification/labels.js';
	import { methodText, statusText, statuses } from '#lib/verification/states.js';

	type Schemas = components['schemas'];

	let {
		verification,
		method,
		ask,
		arrived,
		onchange
	}: {
		verification: Schemas['VerificationDetail'];
		/** How it is being checked, for whoever talks with the person. */
		method?: Schemas['VerificationMethod'];
		/** Asks the person for a photo, while a call lasts. */
		ask?: (photo: Schemas['IdentityPhoto']) => void;
		/** The photo that came in the call, which opens by itself. */
		arrived?: Schemas['IdentityPhoto'];
		/** The decision was kept, or not: another person decided first, or the photos changed. */
		onchange: (decided: boolean) => unknown;
	} = $props();

	const status = $derived(statuses.find((item) => item === verification.status));
	// The face goes first, beside the document it is compared with.
	const photos = $derived(
		verification.photos.toSorted(
			(one, other) => Number(other.photo === 'face') - Number(one.photo === 'face')
		)
	);
	const task = new Task();

	async function decide(body: Schemas['DecisionPut']) {
		const path = { verification_id: verification.id };
		const decided = await task.run(() =>
			api.PUT('/api/verifications/{verification_id}/decision', { params: { path }, body })
		);
		await onchange(decided);
	}
</script>

<div class="flex flex-col gap-6">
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
					<Photo id={verification.id} {photo} {ask} opened={photo.photo === arrived} />
				{/each}
			</ul>
		{/if}
	</section>

	{#if verification.status === 'submitted'}
		<DecisionForm
			submittedAt={verification.submittedAt}
			photos={photos.map((item) => item.photo)}
			{method}
			{task}
			ondecide={decide}
		/>
	{:else if task.failure}
		<p class="font-semibold text-error" role="alert">{m.verification_already()}</p>
	{/if}
</div>
