<script lang="ts">
	import Panel from '#lib/components/patient/Panel.svelte';

	// Wide values such as an email take the whole row
	let { items }: { items: { label: string; value: string; wide?: boolean }[] } = $props();
</script>

<Panel title="Data Pasien">
	<!-- The second column is wide enough for a 16 digit NIK on one line -->
	<dl class="grid grid-cols-[minmax(0,1fr)_9.5rem] gap-x-3 gap-y-4 p-1">
		{#each items as item (item.label)}
			<div class={['min-w-0', item.wide && 'col-span-2']}>
				<dt class="text-xs font-semibold text-neutral-500 uppercase">{item.label}</dt>
				<dd class="pt-0.5 text-sm font-semibold break-words">{item.value}</dd>
			</div>
		{/each}
	</dl>
</Panel>
