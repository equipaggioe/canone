<script lang="ts">
	import { goto, invalidate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/client.js';
	import FailureText from '#lib/components/FailureText.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { Task } from '#lib/state/task.svelte.js';
	import { countryName, documentText, photoText } from '#lib/verification/labels.js';
	import { NOTICE } from '#lib/verification/verified.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// The id of a new one stays the same if the person sends the form again.
	const fresh = crypto.randomUUID();
	const task = new Task();

	let country = $derived(data.open?.country ?? data.countries.at(0)?.country);
	const documents = $derived(
		data.countries.find((item) => item.country === country)?.documents ?? []
	);
	let picked = $derived(data.open?.document);
	const taken = $derived(documents.find((item) => item.document === picked));
	let consent = $state(false);

	async function start(event: SubmitEvent) {
		event.preventDefault();
		if (country === undefined || taken === undefined) return;
		const body = { country, document: taken.document, notice: NOTICE, consent };
		const sent = await task.run(() =>
			api.PUT('/api/verifications/{verification_id}', {
				params: { path: { verification_id: data.open?.id ?? fresh } },
				body
			})
		);
		if (!sent) return;
		await invalidate('app:verification');
		await goto(resolve('/verification'));
	}
</script>

<svelte:head>
	<title>{m.verification_start_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-xl flex-col gap-6 px-4 py-10">
	<h1 class="text-2xl font-semibold">{m.verification_start_title()}</h1>
	<p>{m.verification_start_why()}</p>

	<form class="flex flex-col gap-6" onsubmit={start}>
		{#if data.countries.length > 1}
			<label class="flex flex-col gap-1">
				<span class="font-semibold">{m.verification_country()}</span>
				<select class="field" bind:value={country}>
					{#each data.countries as item (item.country)}
						<option value={item.country}>{countryName(item.country)}</option>
					{/each}
				</select>
			</label>
		{/if}

		<fieldset>
			<legend class="font-semibold">{m.verification_pick()}</legend>
			{#each documents as item (item.document)}
				<label class="choice">
					<input
						class="size-5"
						type="radio"
						name="document"
						required
						value={item.document}
						bind:group={picked}
					/>
					{documentText[item.document]()}
				</label>
			{/each}
		</fieldset>

		{#if taken}
			<div>
				<p class="font-semibold">{m.verification_asked()}</p>
				<ul class="list-disc pl-6">
					{#each taken.photos as photo (photo)}
						<li>{photoText[photo]()}</li>
					{/each}
				</ul>
			</div>
		{/if}

		<div>
			<label class="choice">
				<input class="size-5 shrink-0" type="checkbox" required bind:checked={consent} />
				{m.verification_consent()}
			</label>
			<!-- The notice is of the landing, at the root of the domain. -->
			<a class="link-text" href="/privacy" rel="external" target="_blank">
				{m.verification_notice()}
			</a>
		</div>

		<button class="btn-primary" type="submit" disabled={task.busy}>
			{m.verification_continue()}
		</button>
		<FailureText failure={task.failure} />
	</form>
</main>
