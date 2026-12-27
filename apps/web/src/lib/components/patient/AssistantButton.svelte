<script lang="ts">
	import { Sparkles } from '@lucide/svelte';
	import { resolve } from '$app/paths';

	// Opens with its label for a moment, then shrinks to a round button
	let { expand }: { expand: boolean } = $props();

	let elapsed = $state(false);
	const open = $derived(expand && !elapsed);

	$effect(() => {
		if (!expand) return;
		elapsed = false;
		const timer = setTimeout(() => (elapsed = true), 3500);
		return () => clearTimeout(timer);
	});
</script>

<a
	href={resolve('/(app)/[section]', { section: 'asisten' })}
	aria-label="Tanya Assistant"
	class={[
		'fixed right-5 bottom-[calc(6rem+env(safe-area-inset-bottom))] z-10 flex h-15 items-center overflow-hidden rounded-full bg-primary pl-4 text-white lg:right-8 lg:bottom-8',
		'shadow-[1px_4px_8px_rgb(0_0_0/0.28)] transition-[width,scale] duration-500 ease-in-out active:scale-95 motion-reduce:transition-none',
		open ? 'w-44' : 'w-15'
	]}
>
	<Sparkles size={28} class="shrink-0" />
	<span
		class={[
			'pl-3 text-sm font-semibold whitespace-nowrap transition-opacity duration-300',
			!open && 'opacity-0'
		]}
	>
		Tanya Assistant
	</span>
</a>
