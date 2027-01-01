<script lang="ts">
	import { playing, type CallStatus, type VideoCall } from '#lib/call/video-call.svelte.js';
	import { m } from '#lib/paraglide/messages.js';

	let {
		call,
		waiting,
		small = false,
		onstart,
		onhangup
	}: {
		call: VideoCall;
		/** What this side reads while the other one is not in the room. */
		waiting: string;
		/** Leaves room for something else on the page, as a photo that is asked for. */
		small?: boolean;
		onstart: () => void;
		onhangup: () => void;
	} = $props();

	const text: Record<Exclude<CallStatus, 'waiting'>, () => string> = {
		opening: m.call_opening,
		denied: m.call_denied,
		missing: m.call_missing,
		busy: m.call_busy,
		unsupported: m.call_unsupported,
		connecting: m.call_connecting,
		connected: m.call_connected,
		reconnecting: m.call_reconnecting,
		ended: m.call_ended,
		elsewhere: m.call_elsewhere,
		failed: m.call_failed
	};
	const fixable = $derived(['denied', 'missing', 'busy'].includes(call.status));
</script>

<section class="flex flex-col gap-3" aria-label={m.call_view()}>
	<p class="font-semibold" role="status">
		{call.status === 'waiting' ? waiting : text[call.status]()}
	</p>

	{#if fixable}
		<button class="btn-primary" type="button" onclick={onstart}>{m.call_retry()}</button>
	{:else if call.local && !call.over}
		<div
			class={[
				'relative overflow-hidden rounded-2xl bg-surface-container-highest',
				small ? 'h-36' : 'h-[min(60dvh,32rem)]'
			]}
		>
			<!-- The sound goes apart, so the picture shows even if the browser plays no sound. -->
			<video
				class="h-full w-full object-contain"
				autoplay
				playsinline
				muted
				aria-label={m.call_remote()}
				{@attach playing(call.remote)}
			></video>
			<audio autoplay {@attach playing(call.remote)}></audio>
			{#if !small}
				<video
					class="absolute right-3 bottom-3 h-1/4 max-w-1/3 rounded-lg -scale-x-100"
					autoplay
					playsinline
					muted
					aria-label={m.call_local()}
					{@attach playing(call.local)}
				></video>
			{/if}
		</div>
		<div class="flex flex-wrap gap-3">
			<button class="btn-secondary" type="button" onclick={() => call.mute(!call.muted)}>
				{call.muted ? m.call_unmute() : m.call_mute()}
			</button>
			<button class="btn-secondary" type="button" onclick={() => call.darken(!call.dark)}>
				{call.dark ? m.call_lighten() : m.call_darken()}
			</button>
			<button class="btn bg-error text-on-error" type="button" onclick={onhangup}>
				{m.call_hang_up()}
			</button>
		</div>
	{/if}
</section>
