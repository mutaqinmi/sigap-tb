<script lang="ts">
	import type { Snippet } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';

	type Props = { open: boolean; label: string; children: Snippet };

	let { open = $bindable(), label, children }: Props = $props();

	const motion = $derived({ y: 400, duration: prefersReducedMotion.current ? 0 : 300 });
</script>

{#if open}
	<!-- The data attribute lets the backdrop fade out while the panel slides down -->
	<dialog
		{@attach (node: HTMLDialogElement) => node.showModal()}
		transition:fly={motion}
		onintrostart={(event) => delete event.currentTarget.dataset.closing}
		onoutrostart={(event) => (event.currentTarget.dataset.closing = '')}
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

<style>
	@media (prefers-reduced-motion: no-preference) {
		dialog::backdrop {
			animation: backdrop-in 0.3s ease-out both;
		}

		dialog:global([data-closing])::backdrop {
			animation: backdrop-out 0.3s ease-in both;
		}
	}

	@keyframes backdrop-in {
		from {
			opacity: 0;
		}
	}

	@keyframes backdrop-out {
		to {
			opacity: 0;
		}
	}
</style>