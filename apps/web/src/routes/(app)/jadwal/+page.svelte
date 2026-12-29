<script lang="ts">
	import PageTitle from '#lib/components/patient/PageTitle.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import StaffSchedule from '#lib/components/staff/StaffSchedule.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Jadwal · Sigap-TB</title></svelte:head>

{#if data.visits}
	<!-- The bottom padding keeps the last card clear of the floating button -->
	<div class="mx-auto max-w-md pb-16">
		<PageTitle title="Jadwal Check-Up" />

		<ul class="grid gap-4">
			{#each data.visits as visit, index (visit.title)}
				<li class="rise" style:animation-delay="{index * 0.06}s">
					<VisitCard {...visit} />
				</li>
			{:else}
				<li class="text-center text-sm text-muted">Belum ada jadwal.</li>
			{/each}
		</ul>
	</div>
{:else if data.staff}
	<StaffSchedule data={data.staff} />
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
