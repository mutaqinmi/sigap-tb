<script lang="ts">
	type Props = {
		name: string;
		legend: string;
		options: readonly string[];
		value: string;
	};

	let { name, legend, options, value = $bindable() }: Props = $props();
</script>

<fieldset>
	<legend class="pb-1 text-xs font-semibold text-neutral-500 uppercase">{legend}</legend>
	<div class="grid gap-2">
		{#each options as option (option)}
			<label class="flex cursor-pointer items-center gap-3 text-sm leading-[22px] text-black">
				<input
					type="radio"
					{name}
					value={option}
					bind:group={value}
					class="size-[18px] shrink-0 cursor-pointer appearance-none rounded-full border border-[#e5e5e5] bg-[#f3f5f4] transition-[border-width,border-color] checked:border-[5px] checked:border-[#2f7791] checked:bg-white motion-reduce:transition-none"
				/>
				{option}
			</label>
		{/each}
	</div>
</fieldset>
