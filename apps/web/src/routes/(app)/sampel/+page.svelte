<script lang="ts">
	import { ArrowLeft, Plus } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import SpecimenCard from '#lib/components/SpecimenCard.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Daftar Spesimen · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md">
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/(app)/[section]', { section: 'beranda' })}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Daftar Spesimen</h1>
	</header>

	<Button
		variant="outline"
		class="mt-4 border-2"
		onclick={() => goto(resolve('/(app)/sampel/baru'))}
	>
		<Plus size={18} /> Ajukan Sampel Baru
	</Button>

	<ul class="mt-4 grid gap-4">
		{#each data.specimens as specimen, index (specimen.id)}
			<li class="item" style:animation-delay="{index * 40}ms">
				<SpecimenCard {specimen} />
			</li>
		{:else}
			<li class="text-center text-sm text-muted">Belum ada sampel.</li>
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
