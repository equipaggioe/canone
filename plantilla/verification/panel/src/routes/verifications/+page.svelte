<script lang="ts">
	import { resolve } from '$app/paths';
	import Person from '#lib/components/verification/Person.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import { countryName, documentText, moment } from '#lib/verification/labels.js';
	import { statusText, statuses } from '#lib/verification/states.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const next = $derived(
		new URLSearchParams({ status: data.status, pageToken: data.page.nextPageToken })
	);
</script>

<svelte:head>
	<title>{m.verifications_title()}</title>
</svelte:head>

<main class="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-10">
	<h1 class="text-2xl font-semibold">{m.verifications_title()}</h1>

	<nav aria-label={m.verifications_filter()}>
		<ul class="flex flex-wrap gap-3">
			{#each statuses as status (status)}
				<li>
					<a
						class={status === data.status ? 'btn-primary' : 'btn-secondary'}
						aria-current={status === data.status ? 'page' : undefined}
						href={resolve(`/verifications?status=${status}`)}
					>
						{statusText[status]()}
					</a>
				</li>
			{/each}
		</ul>
	</nav>

	{#if data.page.items.length === 0}
		<p>{data.status === 'submitted' ? m.verifications_none_wait() : m.verifications_none()}</p>
	{:else}
		<ul class="flex flex-col gap-3">
			{#each data.page.items as item (item.id)}
				<li class="card flex flex-wrap items-center justify-between gap-3">
					<div class="min-w-0">
						<p class="font-semibold"><Person accountId={item.accountId} /></p>
						<p>{documentText[item.document]()} · {countryName(item.country)}</p>
						<p class="text-sm text-on-surface-variant">
							{m.verification_sent({ date: moment(item.submittedAt) })}
						</p>
					</div>
					<a class="btn-secondary" href={resolve('/verifications/[id]', { id: item.id })}>
						{item.status === 'submitted' ? m.verification_review() : m.verification_see()}
						<span class="sr-only"><Person accountId={item.accountId} /></span>
					</a>
				</li>
			{/each}
		</ul>
	{/if}

	{#if !data.first || data.page.nextPageToken}
		<nav class="flex flex-wrap gap-3" aria-label={m.verifications_pages()}>
			{#if !data.first}
				<a class="btn-secondary" href={resolve(`/verifications?status=${data.status}`)}>
					{m.verifications_first()}
				</a>
			{/if}
			{#if data.page.nextPageToken}
				<a class="btn-secondary" href={resolve(`/verifications?${next}`)}>
					{m.verifications_next()}
				</a>
			{/if}
		</nav>
	{/if}
</main>
