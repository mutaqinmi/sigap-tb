<script lang="ts">
	import { ChevronDown } from '@lucide/svelte';
	import { untrack } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import SpecimenCard from '#lib/components/SpecimenCard.svelte';
	import type { groupByPatient, Specimen } from '#lib/specimens.ts';

	type Patient = ReturnType<typeof groupByPatient<Specimen>>[number] & { name?: string };

	let { patient }: { patient: Patient } = $props();

	// Open while one of the samples still needs work
	const unfinished = (items: Patient['periods']) =>
		items.some(({ samples }) =>
			samples.some((item) => item.status !== 'selesai' && item.status !== 'tidak_layak')
		);

	let open = $state(untrack(() => unfinished(patient.periods)));
	const duration = $derived(prefersReducedMotion.current ? 0 : 220);
</script>

<section class="rounded-field border border-line bg-surface p-1">
	<h2>
		<button
			type="button"
			aria-expanded={open}
			onclick={() => (open = !open)}
			class="flex min-h-14 w-full cursor-pointer items-center gap-3 px-2.5 py-2 text-left"
		>
			<span class="min-w-0 flex-1">
				<span class="block truncate text-sm font-bold">{patient.patientCode}</span>
				<span class="block truncate text-xs text-muted">
					{patient.name ? `${patient.name} · ` : ''}{patient.total} spesimen
				</span>
			</span>
			<ChevronDown
				size={20}
				class={['shrink-0 text-primary transition-transform', open && 'rotate-180']}
			/>
		</button>
	</h2>

	{#if open}
		<div transition:slide={{ duration }} class="rounded-field border border-line bg-white p-2.5">
			{#each patient.periods as period (period.label)}
				<h3 class="mt-3 mb-2 text-xs font-semibold text-primary uppercase first:mt-0">
					{period.label}
				</h3>
				<ul class="grid gap-2">
					{#each period.samples as specimen (specimen.id)}
						<li><SpecimenCard {specimen} grouped /></li>
					{/each}
				</ul>
			{/each}
		</div>
	{/if}
</section>
