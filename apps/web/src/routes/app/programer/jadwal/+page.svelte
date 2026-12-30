<script lang="ts">
	import StaffSchedule from '#lib/components/staff/StaffSchedule.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Jadwal · Sigap-TB</title></svelte:head>

<StaffSchedule data={data.staff} />
