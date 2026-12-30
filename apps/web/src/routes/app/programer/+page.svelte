<script lang="ts">
	import StaffHome from '#lib/components/staff/StaffHome.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Beranda · Sigap-TB</title></svelte:head>

<StaffHome data={data.staff} />
