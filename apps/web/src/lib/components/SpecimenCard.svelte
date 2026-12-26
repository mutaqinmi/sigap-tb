<script lang="ts">
	import { ChevronRight } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import SpecimenPot from '#lib/components/SpecimenPot.svelte';
	import { CATEGORIES, needsCheck, statusOf, type Specimen } from '#lib/specimens.ts';

	type Props = { specimen: Specimen };

	let { specimen }: Props = $props();

	const status = $derived(statusOf(specimen));
	const category = $derived(CATEGORIES.find((item) => item.value === specimen.category)?.label);
	const href = $derived(
		resolve(
			needsCheck(specimen.status)
				? '/(app)/sampel/[patient]/[category]/kelayakan'
				: '/(app)/sampel/[patient]/[category]',
			{ patient: specimen.patientCode, category: specimen.category }
		)
	);
</script>

<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- resolved above -->
<a
	{href}
	class="flex items-center gap-3 rounded-[10px] border-2 border-[#e8e8e8] p-3 text-sm transition hover:border-primary active:scale-[0.98]"
>
	<span class="flex size-11 shrink-0 items-center justify-center rounded-lg bg-[#f6fbfd]">
		<SpecimenPot class="size-10" />
	</span>
	<span class="min-w-0 flex-1">
		<span class="block font-semibold">{specimen.patientCode}</span>
		<span class="block text-xs font-medium text-muted">{category}</span>
		<span class={['text-xs', status.color]}>{status.label}</span>
	</span>
	<ChevronRight size={20} class="shrink-0 text-primary" />
</a>
