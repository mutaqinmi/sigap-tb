<script lang="ts">
	import { ChevronDown } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';

	import FieldError from '#lib/components/FieldError.svelte';

	type Props = {
		name: string;
		label: string;
		value: string;
		options: { value: string; label: string }[];
		placeholder?: string;
		hint?: string;
		disabled?: boolean;
		error?: string[];
	};

	let {
		name,
		label,
		value = $bindable(),
		options,
		placeholder = 'Pilih',
		hint,
		disabled = false,
		error
	}: Props = $props();

	let open = $state(false);
	let root: HTMLDivElement;
	let trigger: HTMLButtonElement;

	const duration = $derived(prefersReducedMotion.current ? 0 : 200);
	const selected = $derived(options.find((option) => option.value === value));

	function choose(next: string) {
		value = next;
		open = false;
		trigger.focus();
	}

	function escape(event: KeyboardEvent) {
		if (event.key === 'Escape') open = false;
	}

	function outside(event: Event) {
		if (open && !root.contains(event.target as Node)) open = false;
	}
</script>

<svelte:window onclick={outside} onkeydown={escape} />

<div bind:this={root}>
	<span class="text-xs font-semibold text-neutral-500 uppercase">{label}</span>
	<input type="hidden" {name} value={disabled ? '' : value} />
	<button
		bind:this={trigger}
		type="button"
		data-field={name}
		data-invalid={error ? '' : undefined}
		{disabled}
		aria-label="{label}: {selected?.label ?? placeholder}"
		aria-expanded={open}
		onclick={() => (open = !open)}
		class={[
			'mt-1.5 flex h-[46px] w-full cursor-pointer items-center justify-between rounded-[10px] border-2 bg-white px-3.5 text-left text-sm transition-colors focus-visible:border-primary focus-visible:outline-none disabled:cursor-not-allowed disabled:bg-[#f2f2f2] disabled:text-neutral-400',
			error ? 'border-red-600' : 'border-[#e8e8e8]'
		]}
	>
		<span class={[!selected && placeholder !== 'Pilih' && 'text-neutral-500']}>
			{selected?.label ?? placeholder}
		</span>
		<ChevronDown
			size={20}
			class={['shrink-0 text-neutral-400 transition-transform', open && 'rotate-180']}
		/>
	</button>

	{#if open && !disabled}
		<div
			transition:slide={{ duration }}
			class="mt-1 overflow-hidden rounded-[10px] border-2 border-[#e8e8e8] bg-white shadow-md"
		>
			<p class="px-3.5 py-2.5 text-sm">Pilih</p>
			{#each options as option (option.value)}
				<button
					type="button"
					aria-pressed={option.value === value}
					onclick={() => choose(option.value)}
					class={[
						'flex min-h-11 w-full cursor-pointer items-center justify-between gap-3 px-3.5 text-left text-sm hover:bg-primary-soft',
						option.value === value && 'bg-surface'
					]}
				>
					{option.label}
					<span
						class={[
							'size-4 shrink-0 rounded-full border transition-all',
							option.value === value ? 'border-4 border-primary' : 'border-neutral-200'
						]}
					></span>
				</button>
			{/each}
		</div>
	{/if}

	<FieldError errors={error} />
	{#if hint}<span class="mt-1 block text-xs text-neutral-400 italic">{hint}</span>{/if}
</div>
