<script lang="ts">
	type Props = {
		label: string;
		tabs: { value: string; label: string }[];
		value: string;
		onchange?: (value: string) => void;
	};

	let { label, tabs, value = $bindable(), onchange }: Props = $props();

	const index = $derived(tabs.findIndex((tab) => tab.value === value));
</script>

<div class="relative flex border-b border-transparent" role="tablist" aria-label={label}>
	{#each tabs as tab (tab.value)}
		<button
			type="button"
			role="tab"
			aria-selected={tab.value === value}
			onclick={() => {
				value = tab.value;
				onchange?.(tab.value);
			}}
			class={[
				'h-11 flex-1 cursor-pointer text-sm font-semibold transition-colors',
				tab.value === value ? 'text-primary' : 'text-ink'
			]}
		>
			{tab.label}
		</button>
	{/each}
	<span
		class="absolute bottom-0 left-0 h-0.5 bg-primary transition-transform duration-300 motion-reduce:transition-none"
		style:width="{100 / tabs.length}%"
		style:transform="translateX({index * 100}%)"
	></span>
</div>
