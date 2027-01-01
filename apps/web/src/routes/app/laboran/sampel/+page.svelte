<script lang="ts">
	import { Plus } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import SpecimenCard from '#lib/components/SpecimenCard.svelte';

	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { labList } from '#lib/queries/lab.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => labList(route.user));
	const data = $derived(query.data!);
</script>

<svelte:head><title>Daftar Spesimen · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
		<h1 class="text-center text-xl font-semibold">Daftar Spesimen</h1>

		<Button
			variant="outline"
			class="mt-4 border-2"
			onclick={() => goto(resolve('/app/laboran/sampel/baru'))}
		>
			<Plus size={18} /> Ajukan Sampel Baru
		</Button>

		<ul class="mt-4 grid items-start gap-2 md:grid-cols-2">
			{#each data.specimens as specimen, index (specimen.id)}
				<li class="item" style:animation-delay="{index * 40}ms">
					<SpecimenCard {specimen} />
				</li>
			{:else}
				<li class="col-span-full text-center text-sm text-muted">Belum ada sampel.</li>
			{/each}
		</ul>
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.item {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
