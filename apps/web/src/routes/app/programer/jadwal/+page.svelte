<script lang="ts">
	import StaffSchedule from '#lib/components/staff/StaffSchedule.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import { page } from '$app/state';
	import QueryState from '#lib/components/QueryState.svelte';
	import { clinicCalendar, clinicDay } from '#lib/queries/clinicSessions.ts';
	let { data }: PageProps = $props();
	const query = createQuery(() => clinicCalendar(data.user));
</script>

<svelte:head><title>Jadwal · Sigap-TB</title></svelte:head>

{#if query.isError || !query.data}
	<QueryState {query} />
{:else}
	<StaffSchedule
		data={{
			header: query.data.header,
			...clinicDay(query.data.rows, page.url.searchParams.get('tanggal'))
		}}
	/>
{/if}
