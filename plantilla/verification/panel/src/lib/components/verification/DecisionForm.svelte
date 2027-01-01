<script lang="ts">
	import type { components } from '#lib/api/schema.js';
	import FailureText from '#lib/components/FailureText.svelte';
	import { m } from '#lib/paraglide/messages.js';
	import type { Task } from '#lib/state/task.svelte.js';
	import { Decision } from '#lib/verification/decision.svelte.js';
	import { photoText } from '#lib/verification/labels.js';
	import { methodText, outcomeText } from '#lib/verification/states.js';

	type Schemas = components['schemas'];

	let {
		submittedAt,
		photos,
		method,
		task,
		ondecide
	}: {
		submittedAt: string;
		photos: Schemas['IdentityPhoto'][];
		/** How it is being checked, chosen beforehand. */
		method?: Schemas['VerificationMethod'];
		task: Task;
		ondecide: (decision: Schemas['DecisionPut']) => void;
	} = $props();

	const decision = new Decision();
	$effect(() => {
		if (method) decision.method = method;
	});
	const outcomes = Object.keys(outcomeText) as Schemas['VerificationOutcome'][];
	const methods = Object.keys(methodText) as Schemas['VerificationMethod'][];
	// The browser asks for the other fields; it cannot ask for one of several boxes.
	let incomplete = $state(false);

	function decide(event: SubmitEvent) {
		event.preventDefault();
		const body = decision.on(submittedAt);
		incomplete = body === null;
		if (body) ondecide(body);
	}
</script>

<form class="card flex flex-col gap-5" onsubmit={decide}>
	<fieldset>
		<legend class="text-lg font-semibold">{m.verification_decision()}</legend>
		{#each outcomes as outcome (outcome)}
			<label class="choice">
				<input
					class="size-5"
					type="radio"
					name="outcome"
					required
					value={outcome}
					bind:group={decision.outcome}
				/>
				{outcomeText[outcome]()}
			</label>
		{/each}
	</fieldset>

	{#if decision.outcome === 'approved'}
		<fieldset>
			<legend class="font-semibold">{m.verification_how()}</legend>
			{#each methods as method (method)}
				<label class="choice">
					<input
						class="size-5"
						type="radio"
						name="method"
						required
						value={method}
						bind:group={decision.method}
					/>
					{methodText[method]()}
				</label>
			{/each}
		</fieldset>
	{:else if decision.outcome}
		{#if decision.outcome === 'returned'}
			<fieldset aria-describedby={incomplete ? 'incomplete' : undefined}>
				<legend class="font-semibold">{m.verification_which()}</legend>
				{#each photos as photo (photo)}
					<label class="choice">
						<input
							class="size-5"
							type="checkbox"
							name="photos"
							value={photo}
							bind:group={decision.photos}
						/>
						{photoText[photo]()}
					</label>
				{/each}
			</fieldset>
		{/if}
		<label class="flex flex-col gap-1">
			<span class="font-semibold">{m.verification_reason()}</span>
			<textarea class="field" required maxlength="500" rows="3" bind:value={decision.reason}
			></textarea>
		</label>
	{/if}

	{#if incomplete}
		<p id="incomplete" class="font-semibold text-error" role="alert">
			{decision.outcome === 'returned'
				? m.verification_incomplete_return()
				: m.verification_incomplete()}
		</p>
	{/if}
	<button class="btn-primary" type="submit" disabled={task.busy}>{m.verification_decide()}</button>
	<FailureText failure={task.failure} />
</form>
