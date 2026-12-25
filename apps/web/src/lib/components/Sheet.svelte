<script lang="ts">
	import type { Snippet } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';

	type Props = { open: boolean; label: string; children: Snippet };

	let { open = $bindable(), label, children }: Props = $props();

	const motion = $derived({ y: 400, duration: prefersReducedMotion.current ? 0 : 300 });
</script>

{#if open}
	<dialog
		{@attach (node) => node.showModal()}
		transition:fly={motion}
		aria-label={label}
		oncancel={(event) => {
			event.preventDefault();
			open = false;
		}}
		onclick={(event) => event.target === event.currentTarget && (open = false)}
		class="mx-auto mt-auto mb-0 w-full max-w-md rounded-t-3xl text-ink backdrop:bg-black/50 lg:mb-auto lg:rounded-3xl"
	>
		<div class="px-5 pt-3 pb-[calc(1.25rem+env(safe-area-inset-bottom))]">
			<div class="mx-auto mb-4 h-1 w-9 rounded-full bg-line"></div>
			{@render children()}
		</div>
	</dialog>
{/if}