<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Countdown from '#lib/components/Countdown.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// How many timeline steps each status has passed
	const REACHED = {
		dikumpulkan: 1,
		dalam_perjalanan: 1,
		diterima: 2,
		layak: 2,
		tidak_layak: 2,
		proses_uji: 3,
		diuji: 3,
		selesai: 4
	};

	const reached = $derived(REACHED[data.status]);
	const steps = $derived([
		['Pot Spesimen Dikirim', `Perjalanan ke ${data.examiningFacility}`],
		['Pot Spesimen Diterima', `QR dipindai di ${data.examiningFacility}`],
		['Pot Spesimen Diperiksa', 'Uji spesimen sedang berjalan'],
		['Hasil Lab Keluar', 'Hasil analisis telah dikirim ke faskes asal']
	]);

	const stamp = new Intl.DateTimeFormat('id-ID', {
		day: 'numeric',
		month: 'long',
		year: 'numeric',
		hour: '2-digit',
		minute: '2-digit',
		timeZone: 'Asia/Jakarta'
	});
</script>

<svelte:head><title>Status Sampel · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md">
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/(app)/sampel/[patient]/[category]/qr', {
				patient: page.params.patient!,
				category: page.params.category!
			})}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-lg font-bold">Status Sampel</h1>
	</header>

	<div class="mt-4 flex items-center justify-between rounded-card bg-surface p-5 shadow-card">
		<div>
			<p class="text-sm text-primary">Sisa waktu simpan</p>
			<Countdown deadline={data.deadline} class="text-2xl font-bold" />
		</div>
		<figure class="text-center text-xs font-bold">
			<img src={data.qr} alt="QR Code sampel" class="size-20" />
			<figcaption class="mt-1">{data.code}</figcaption>
		</figure>
	</div>

	<section class="mt-4 rounded-field border border-line bg-surface p-1">
		<h2 class="px-2 py-2 text-sm font-bold">Linimasa Status</h2>
		<ol class="rounded-field border border-line bg-white p-3">
			<!-- Like a parcel tracker: a step appears, with its dot and line, once it has happened -->
			{#each steps.slice(0, reached) as [title, note], index (title)}
				<li class="relative pb-5 pl-9 last:pb-0" style:animation-delay="{index * 90}ms">
					{#if index < reached - 1}
						<span class="absolute top-5 bottom-0 left-2.5 border-l border-dashed border-line"
						></span>
					{/if}
					<span class="absolute top-0 left-0 size-5 rounded-full border-4 border-primary bg-white"
					></span>
					{#if data.moments[index]}
						<span class="block text-xs text-muted">
							{stamp.format(data.moments[index]).replace(' pukul ', ', ').replace('.', ':')}
						</span>
					{/if}
					<span class="block font-bold text-primary">{title}</span>
					<span class="text-sm text-muted">{note}</span>
				</li>
			{/each}
		</ol>
	</section>
</div>

<style>
	li {
		animation: slide-in 0.3s ease-out backwards;
	}

	@keyframes slide-in {
		from {
			opacity: 0;
			translate: 0 8px;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		li {
			animation: none;
		}
	}
</style>
