<script lang="ts">
	import type { Snippet } from 'svelte';

	let { class: className = '', children }: { class?: string; children: Snippet } = $props();
</script>

<div class={['rounded-card bg-white p-4 shadow-card', className]}>
	{@render children()}
</div>