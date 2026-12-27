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

	const LIMIT = 4;
	const GAP = 4;

	let input: HTMLInputElement;
	let list: HTMLUListElement;
	let open = $state(false);
	let active = $state(0);

	const visible = $derived(items.slice(0, LIMIT));
	const shown = $derived(open && visible.length > 0);
	const duration = $derived(prefersReducedMotion.current ? 0 : 180);

	// The list floats above the page, so nothing moves. It opens upwards when there is no room
	// below (for example above the phone keyboard) and never goes past the screen edge.
	function place() {
		const field = input.getBoundingClientRect();
		const screen = window.visualViewport;
		const top = screen?.offsetTop ?? 0;
		const bottom = top + (screen?.height ?? window.innerHeight);

		list.style.left = `${field.left}px`;
		list.style.width = `${field.width}px`;
		list.style.maxHeight = '';

		const wanted = list.scrollHeight + 2;
		const below = bottom - field.bottom - GAP * 2;
		const above = field.top - top - GAP * 2;
		const upwards = below < wanted && above > below;
		const height = Math.min(wanted, Math.max(upwards ? above : below, 0));

		list.style.maxHeight = `${height}px`;
		list.style.top = `${upwards ? field.top - GAP - height : field.bottom + GAP}px`;
	}

	$effect(() => {
		// Read the items so the list is measured again when they change
		if (!shown || !visible.length) {
			list.hidePopover();
			return;
		}
		list.showPopover();
		place();

		const controller = new AbortController();
		const options = { signal: controller.signal, capture: true, passive: true };
		window.addEventListener('scroll', place, options);
		window.addEventListener('resize', place, options);
		window.visualViewport?.addEventListener('resize', place, options);
		window.visualViewport?.addEventListener('scroll', place, options);
		return () => controller.abort();
	});

	function choose(item: Item) {
		open = false;
		onselect(item);
	}

	function keydown(event: KeyboardEvent) {
		if (!shown) return;
		if (event.key === 'ArrowDown') active = (active + 1) % visible.length;
		else if (event.key === 'ArrowUp') active = (active - 1 + visible.length) % visible.length;
		else if (event.key === 'Enter') choose(visible[active] ?? visible[0]);
		else if (event.key === 'Escape') open = false;
		else return;
		event.preventDefault();
		event.stopPropagation();
	}
</script>

<div>
	<label for={id} class="mb-1.5 block text-xs font-semibold text-muted uppercase">{label}</label>
	<input
		bind:this={input}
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
			'h-12 w-full rounded-field border bg-white px-3.5 text-sm font-medium text-ellipsis focus:outline-none',
			error ? 'border-red-600' : 'border-line focus:border-primary'
		]}
	/>

	<!-- A popover is drawn above everything, so a bottom sheet cannot cut it off -->
	<ul
		bind:this={list}
		id="{id}-list"
		popover="manual"
		role="listbox"
		aria-label={label}
		class="fixed inset-auto m-0 overflow-y-auto overscroll-contain rounded-field border border-line bg-white p-0 text-ink shadow-lg"
	>
		{#each visible as item, index (item.value)}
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
				<span class="truncate font-semibold">{item.label}</span>
				{#if item.detail}<span class="truncate text-xs text-muted">{item.detail}</span>{/if}
			</li>
		{/each}
	</ul>

	{#if error}
		<p id="{id}-error" transition:slide={{ duration }} class="mt-1 text-xs text-red-700">
			{error[0]}
		</p>
	{/if}
</div>
