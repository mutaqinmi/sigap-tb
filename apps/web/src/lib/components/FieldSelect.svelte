<script lang="ts">
	import { ChevronDown } from '@lucide/svelte';

	type Props = {
		name: string;
		label: string;
		value: string;
		options: { value: string; label: string }[];
		placeholder?: string;
		hint?: string;
		disabled?: boolean;
	};

	let {
		name,
		label,
		value = $bindable(),
		options,
		placeholder = 'Pilih',
		hint,
		disabled = false
	}: Props = $props();
</script>

<label class="block">
	<span class="text-xs font-semibold text-neutral-500 uppercase">{label}</span>
	<span class="relative mt-1.5 block">
		<select
			{name}
			bind:value
			{disabled}
			required={!disabled}
			class={[
				'h-[46px] w-full cursor-pointer appearance-none rounded-[10px] border-2 border-[#e8e8e8] bg-white pr-10 pl-3.5 text-sm transition-colors focus:border-primary focus:outline-none disabled:cursor-not-allowed disabled:bg-[#f2f2f2] disabled:text-neutral-400',
				// The long placeholder is greyed like in the design
				value === '' && placeholder !== 'Pilih' && 'text-neutral-500'
			]}
		>
			<option value="" disabled>{placeholder}</option>
			{#each options as option (option.value)}
				<option value={option.value}>{option.label}</option>
			{/each}
		</select>
		<ChevronDown
			size={20}
			class="pointer-events-none absolute top-1/2 right-3.5 -translate-y-1/2 text-neutral-400"
		/>
	</span>
	{#if hint}<span class="mt-1 block text-xs text-neutral-400 italic">{hint}</span>{/if}
</label>