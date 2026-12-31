<script lang="ts">
	import PageTitle from '#lib/components/patient/PageTitle.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { visits } from '#lib/queries/visits.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => visits(route.user));
	const data = $derived(query.data!);
</script>

<svelte:head><title>Jadwal · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<!-- The bottom padding keeps the last card clear of the floating button -->
	<div class="mx-auto max-w-md pb-16">
		<PageTitle title="Jadwal Check-Up" />

		<ul class="grid gap-4">
			{#each data.visits as visit, index (visit.id)}
				<li class="rise" style:animation-delay="{index * 0.06}s">
					<VisitCard {...visit} />
				</li>
			{:else}
				<li class="text-center text-sm text-muted">Belum ada jadwal.</li>
			{/each}
		</ul>
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
