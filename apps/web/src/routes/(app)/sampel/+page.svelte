<script lang="ts">
	import { Plus } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import PatientSpecimens from '#lib/components/PatientSpecimens.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Daftar Spesimen · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
	<h1 class="flex h-11 items-center justify-center text-xl font-semibold">Daftar Spesimen</h1>

	<Button
		variant="outline"
		class="mt-4 border-2"
		onclick={() => goto(resolve('/(app)/sampel/baru'))}
	>
		<Plus size={18} /> Ajukan Sampel Baru
	</Button>

	<ul class="mt-4 grid items-start gap-4 md:grid-cols-2">
		{#each data.patients as patient, index (patient.patientCode)}
			<li class="item" style:animation-delay="{index * 40}ms">
				<PatientSpecimens {patient} />
			</li>
		{:else}
			<li class="col-span-full text-center text-sm text-muted">Belum ada sampel.</li>
		{/each}
	</ul>
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.item {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
