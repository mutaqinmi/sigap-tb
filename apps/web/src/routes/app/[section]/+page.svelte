<script lang="ts">
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>{data.title} · Sigap-TB</title></svelte:head>

<h1 class="text-xl font-bold">{data.title}</h1>