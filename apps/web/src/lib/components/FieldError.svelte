<script lang="ts">
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';

	let { errors }: { errors?: string[] } = $props();
</script>

{#if errors}
	<span
		role="alert"
		transition:slide={{ duration: prefersReducedMotion.current ? 0 : 180 }}
		class="mt-1 block text-xs font-medium text-red-700 normal-case"
	>
		{errors[0]}
	</span>
{/if}
