<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// Dummy countdown until the API provides the storage deadline
	let remaining = $state(6 * 60 * 60);

	$effect(() => {
		const deadline = Date.now() + 6 * 60 * 60 * 1000;
		const timer = setInterval(() => {
			remaining = Math.max(0, Math.round((deadline - Date.now()) / 1000));
		}, 1000);
		return () => clearInterval(timer);
	});

	const clock = $derived(
		[Math.floor(remaining / 3600), Math.floor(remaining / 60) % 60, remaining % 60]
			.map((part) => String(part).padStart(2, '0'))
			.join(' : ')
	);

	// Only the first step is reached in this dummy data
	const reached = 1;
	const steps = [
		['Pot Spesimen Dikirim', 'Perjalanan ke faskes pemeriksa'],
		['Pot Spesimen Diterima', 'QR dipindai di faskes pemeriksa'],
		['Pot Spesimen Diperiksa', 'Uji spesimen sedang berjalan'],
		['Hasil Lab Keluar', 'Hasil analisis telah dikirim ke faskes asal']
	];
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
			<p class="text-2xl font-bold tabular-nums" role="timer">{clock}</p>
		</div>
		<figure class="text-center text-xs font-bold">
			<img src={data.qr} alt="QR Code sampel" class="size-20" />
			<figcaption class="mt-1">{data.patientCode}</figcaption>
		</figure>
	</div>

	<section class="mt-4 rounded-field border border-line bg-surface p-1">
		<h2 class="px-2 py-2 text-sm font-bold">Linimasa Status</h2>
		<ol class="rounded-field border border-line bg-white p-3">
			{#each steps as [title, note], index (title)}
				<li class="relative pb-5 pl-9 last:pb-0" style:animation-delay="{index * 90}ms">
					{#if index < steps.length - 1}
						<span class="absolute top-5 bottom-0 left-2.5 border-l border-dashed border-line"></span>
					{/if}
					<span
						class={[
							'absolute top-0 left-0 size-5 rounded-full border-4',
							index < reached ? 'border-primary bg-white' : 'border-line bg-line'
						]}
					></span>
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