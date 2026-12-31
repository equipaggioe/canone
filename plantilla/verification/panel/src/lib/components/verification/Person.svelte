<script lang="ts">
	// sveltekit.md, «Verificación»: each repository completes it. The product knows what the person
	// said of itself, as its name and its birthday: whoever decides compares it with the document.
	let { accountId }: { accountId: string } = $props();
</script>

<span class="wrap-anywhere">{accountId}</span>
