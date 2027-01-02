<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import HealthForm from '#lib/components/patient/HealthForm.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const back = $derived(
		page.url.searchParams.get('from') === 'profil'
			? resolve('/app/pasien/profil')
			: resolve('/app/pasien')
	);
	import { createQuery } from '@tanstack/svelte-query';
	import { screening } from '#lib/queries/screening.ts';
	import QueryState from '#lib/components/QueryState.svelte';
	const query = createQuery(() => screening(data.user));
</script>

<svelte:head><title>Data Kesehatan Awal · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md">
	<header class="grid grid-cols-[44px_1fr_44px] items-center pb-5">
		<a
			href={back}
			aria-label="Kembali"
			class="flex size-11 items-center justify-center rounded-full text-primary transition active:scale-90"
		>
			<ArrowLeft size={24} />
		</a>
		<h1 class="text-center text-xl font-semibold">Data Kesehatan Awal</h1>
	</header>

	{#if query.isError || !query.data}<QueryState {query} />{:else}
		<HealthForm
			patientId={query.data.id}
			saved={query.data.saved}
			byCompanion={query.data.byCompanion}
			companion={data.user.is_companion === true}
		/>
	{/if}
</div>
