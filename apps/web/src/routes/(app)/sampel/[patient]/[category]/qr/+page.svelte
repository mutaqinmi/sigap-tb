<script lang="ts">
	import { ArrowLeft, Printer } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Button from '#lib/components/Button.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Pratinjau QR Code · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md">
	<header class="relative flex h-11 items-center justify-center print:hidden">
		<a
			href={resolve('/(app)/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-lg font-bold">Pratinjau QR Code</h1>
	</header>

	<figure class="label mt-4 rounded-card bg-surface p-5 text-center shadow-card">
		<p class="text-sm text-primary print:hidden">Tempel di pot spesimen!</p>
		<img src={data.qr} alt="QR Code sampel {data.code}" class="mx-auto my-3 w-60" />
		<p class="mb-3 font-mono text-xl font-bold tracking-wider">{data.code}</p>
		<figcaption>
			<span class="block text-2xl font-bold">{data.patientCode}</span>
			<span class="text-sm text-muted">{data.categoryLabel}</span>
		</figcaption>
	</figure>

	<div class="print:hidden">
		<Button variant="outline" class="mt-4" onclick={() => window.print()}>
			<Printer size={18} /> Cetak
		</Button>
		<a
			href={resolve('/(app)/sampel/[patient]/[category]/status', {
				patient: page.params.patient!,
				category: page.params.category!
			})}
			class="mt-2 flex h-11 items-center justify-center text-sm font-semibold text-primary"
		>
			Lihat Linimasa Status
		</a>
	</div>
</div>

<style>
	.label {
		animation: pop 0.35s ease-out backwards;
	}

	@keyframes pop {
		from {
			opacity: 0;
			scale: 0.92;
		}
	}

	/* Print only the label, without the app menu */
	@media print {
		:global(nav) {
			display: none;
		}

		.label {
			animation: none;
			box-shadow: none;
		}
	}
</style>
