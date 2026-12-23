<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { HTMLButtonAttributes } from 'svelte/elements';

	type Props = HTMLButtonAttributes & {
		variant?: 'primary' | 'outline';
		children: Snippet;
	};

	let { variant = 'primary', class: className, children, ...rest }: Props = $props();

	const variants = {
		primary: 'bg-primary text-white hover:bg-primary-hover',
		outline: 'border border-primary text-primary hover:bg-primary-soft'
	};
</script>

<button
	class={[
		'flex h-12 w-full cursor-pointer items-center justify-center gap-2 rounded-full px-5 text-sm font-bold transition-colors',
		'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary',
		'disabled:cursor-not-allowed disabled:opacity-60',
		variants[variant],
		className
	]}
	{...rest}
>
	{@render children()}
</button>