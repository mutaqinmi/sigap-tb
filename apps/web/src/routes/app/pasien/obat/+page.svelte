<script lang="ts">
	import MedicationCard from '#lib/components/patient/MedicationCard.svelte';
	import PageTitle from '#lib/components/patient/PageTitle.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { medications } from '#lib/queries/medication.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => ({
		queryKey: ['medication', route.user.id],
		queryFn: async ({ signal }) => ({ medications: await medications(signal) })
	}));
	const data = $derived(query.data!);
</script>

<svelte:head><title>Obat · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md pb-16">
		<PageTitle title="Daftar Obat dan Jadwal Minum" />

		<div class="rise">
			<Panel title={route.user.is_companion ? 'Jadwal Minum Obat Pasien' : 'Jadwal Minum Obat'}>
				{#each data.medications as item (item.id)}
					<MedicationCard {...item} />
				{:else}<p class="p-2 text-sm text-muted">Tidak ada jadwal obat hari ini.</p>{/each}
			</Panel>
		</div>
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
