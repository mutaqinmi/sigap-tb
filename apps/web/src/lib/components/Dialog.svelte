<script lang="ts">
	import type { Snippet } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { scale } from 'svelte/transition';

	type Props = { open: boolean; label: string; onclose: () => void; children: Snippet };

	let { open, label, onclose, children }: Props = $props();

	const motion = $derived({ start: 0.92, duration: prefersReducedMotion.current ? 0 : 200 });
</script>

{#if open}
	<dialog
		{@attach (node: HTMLDialogElement) => node.showModal()}
		transition:scale={motion}
		aria-label={label}
		oncancel={(event) => {
			event.preventDefault();
			onclose();
		}}
		class="m-auto w-[min(22rem,calc(100%-2.5rem))] rounded-card p-5 text-center text-ink shadow-card backdrop:bg-black/50"
	>
		{@render children()}
	</dialog>
{/if}
