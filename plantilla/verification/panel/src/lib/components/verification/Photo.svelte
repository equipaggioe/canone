<script lang="ts">
	import { untrack } from 'svelte';
	import type { components } from '#lib/api/schema.js';
	import { m } from '#lib/paraglide/messages.js';
	import { moment, photoText } from '#lib/verification/labels.js';

	type Schemas = components['schemas'];

	let {
		id,
		photo,
		ask,
		opened = false
	}: {
		id: string;
		photo: Schemas['VerificationPhoto'];
		/** Asks the person to take it again, while a call lasts. */
		ask?: (photo: Schemas['IdentityPhoto']) => void;
		/** Whether it opens by itself, as one that was just asked for. */
		opened?: boolean;
	} = $props();

	// Asked for only when it is opened: the server logs each photo that is read.
	let open = $state(untrack(() => opened));
	let broken = $state(false);
	let large = $state(false);

	const label = $derived(photoText[photo.photo]());

	function toggle() {
		open = !open;
		broken = false;
		large = false;
	}
</script>

<li class={['card flex flex-col gap-3', large && 'col-span-full']}>
	<div>
		<h3 class="font-semibold">{label}</h3>
		<p class="text-sm text-on-surface-variant">
			{m.verification_photo_sent({ date: moment(photo.createdAt) })}
		</p>
		{#if photo.refused}
			<p class="text-sm font-semibold">{m.verification_photo_refused()}</p>
		{/if}
	</div>
	<div class="flex flex-wrap gap-3">
		<button class="btn-secondary" type="button" aria-expanded={open} onclick={toggle}>
			{open ? m.verification_photo_hide() : m.verification_photo_show()}
			<span class="sr-only">{label}</span>
		</button>
		{#if open && !broken}
			<button
				class="btn-secondary"
				type="button"
				aria-pressed={large}
				onclick={() => (large = !large)}
			>
				{m.verification_photo_enlarge()}
				<span class="sr-only">{label}</span>
			</button>
		{/if}
		{#if ask}
			<button class="btn-secondary" type="button" onclick={() => ask(photo.photo)}>
				{m.verification_photo_ask()}
				<span class="sr-only">{label}</span>
			</button>
		{/if}
	</div>
	{#if broken}
		<p class="font-semibold text-error" role="alert">{m.verification_photo_failed()}</p>
	{:else if open}
		<img
			class="w-full rounded-lg"
			src={`/api/verifications/${id}/files/${photo.id}`}
			alt={label}
			onerror={() => (broken = true)}
		/>
	{/if}
</li>
