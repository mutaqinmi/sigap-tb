<script lang="ts">
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';

	type Item = { value: string; label: string; detail?: string };

	type Props = {
		id: string;
		label: string;
		name?: string;
		value: string;
		items: Item[];
		placeholder?: string;
		inputmode?: 'text' | 'numeric';
		maxlength?: number;
		error?: string[];
		oninput?: (value: string) => void;
		onselect: (item: Item) => void;
	};

	let {
		id,
		label,
		name,
		value = $bindable(),
		items,
		placeholder,
		inputmode = 'text',
		maxlength,
		error,
		oninput,
		onselect
	}: Props = $props();

	let open = $state(false);
	let active = $state(0);

	const shown = $derived(open && items.length > 0);
	const duration = $derived(prefersReducedMotion.current ? 0 : 180);

	function choose(item: Item) {
		open = false;
		onselect(item);
	}

	function keydown(event: KeyboardEvent) {
		if (!shown) return;
		if (event.key === 'ArrowDown') active = (active + 1) % items.length;
		else if (event.key === 'ArrowUp') active = (active - 1 + items.length) % items.length;
		else if (event.key === 'Enter') choose(items[active] ?? items[0]);
		else if (event.key === 'Escape') open = false;
		else return;
		event.preventDefault();
		event.stopPropagation();
	}
</script>

<div>
	<label for={id} class="mb-1.5 block text-xs font-semibold text-muted uppercase">{label}</label>
	<input
		{id}
		{name}
		{placeholder}
		{inputmode}
		{maxlength}
		bind:value
		role="combobox"
		aria-expanded={shown}
		aria-controls="{id}-list"
		aria-autocomplete="list"
		aria-activedescendant={shown ? `${id}-${active}` : undefined}
		aria-invalid={error ? 'true' : undefined}
		aria-describedby={error ? `${id}-error` : undefined}
		autocomplete="off"
		onfocus={() => (open = true)}
		onblur={() => (open = false)}
		oninput={(event) => {
			open = true;
			active = 0;
			oninput?.(event.currentTarget.value);
		}}
		onkeydown={keydown}
		class={[
			'h-12 w-full rounded-field border bg-white px-3.5 text-sm font-medium focus:outline-none',
			error ? 'border-red-600' : 'border-line focus:border-primary'
		]}
	/>

	<!-- Part of the page flow, so it is never cut off inside a bottom sheet -->
	<ul
		id="{id}-list"
		role="listbox"
		aria-label={label}
		class={[
			'mt-1 overflow-hidden rounded-field border border-line bg-white shadow-md',
			!shown && 'hidden'
		]}
	>
		{#each items as item, index (item.value)}
			<!-- The keyboard is handled by the input above -->
			<!-- svelte-ignore a11y_click_events_have_key_events -->
			<li
				id="{id}-{index}"
				role="option"
				aria-selected={index === active}
				onpointerdown={(event) => event.preventDefault()}
				onclick={() => choose(item)}
				class={[
					'flex min-h-11 cursor-pointer flex-col justify-center px-3.5 py-2 text-sm hover:bg-primary-soft',
					index === active && 'bg-surface'
				]}
			>
				<span class="font-semibold">{item.label}</span>
				{#if item.detail}<span class="text-xs text-muted">{item.detail}</span>{/if}
			</li>
		{/each}
	</ul>

	{#if error}
		<p id="{id}-error" transition:slide={{ duration }} class="mt-1 text-xs text-red-700">
			{error[0]}
		</p>
	{/if}
</div>
