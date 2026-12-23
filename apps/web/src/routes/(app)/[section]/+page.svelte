<script lang="ts">
	import Card from '#lib/components/Card.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>{data.title} · Sigap-TB</title></svelte:head>

<h1 class="text-xl font-bold">{data.title}</h1>
<Card class="mt-4">
	<p class="text-sm text-muted">Halaman ini menunggu desain yang disepakati.</p>
</Card>