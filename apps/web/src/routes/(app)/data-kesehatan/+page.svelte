<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import HealthForm from '#lib/components/patient/HealthForm.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Data Kesehatan Awal · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md">
	<header class="grid grid-cols-[44px_1fr_44px] items-center pb-5">
		<a
			href={resolve('/(app)/beranda')}
			aria-label="Kembali"
			class="flex size-11 items-center justify-center rounded-full text-primary transition active:scale-90"
		>
			<ArrowLeft size={24} />
		</a>
		<h1 class="text-center text-xl font-semibold">Data Kesehatan Awal</h1>
	</header>

	<HealthForm data={data.form} saved={data.saved} />
</div>
