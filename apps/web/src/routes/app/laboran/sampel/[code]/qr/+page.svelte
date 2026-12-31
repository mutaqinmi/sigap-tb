<script lang="ts">
	import { Printer } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import { specimen } from '#lib/queries/checkSpecimen.ts';
	import { periods } from '#lib/queries/lab.ts';
	import { periodLabel } from '#lib/specimens.ts';
	import QueryState from '#lib/components/QueryState.svelte';
	let { data: route, params }: PageProps = $props();
	const query = createQuery(() => specimen(route.user.id, params.code));
</script>

<svelte:head><title>QR Code · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	{@const item = query.data}
	{@const data = {
		code: item.qr_code,
		qr: resolve('/api/v1/[...path]', { path: 'specimens/' + item.id + '/qrcode' }),
		categoryLabel: item.category ?? 'Spesimen',
		periodLabel: periodLabel({ period: periods[item.examination_period ?? ''] ?? 'unknown' })
	}}

	<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col">
		<h1 class="flex h-11 items-center justify-center text-xl font-semibold print:hidden">
			QR Code
		</h1>

		<div class="pb-6">
			<div class="label mt-4 rounded-card bg-white p-5 text-center shadow-card">
				<figure>
					<p class="text-sm text-primary print:hidden">Tempel di pot spesimen!</p>
					<img src={data.qr} alt="QR Code sampel {data.code}" class="mx-auto my-3 w-60" />
					<figcaption>
						<!-- The pot carries only the sample code, never the NIK -->
						<span class="block font-mono text-2xl font-bold tracking-wider">{data.code}</span>
						<span class="block text-sm text-muted">{data.categoryLabel}</span>
						<span class="block text-sm text-muted">{data.periodLabel}</span>
					</figcaption>
				</figure>

				<div class="print:hidden">
					<Button class="mt-6" onclick={() => window.print()}>
						<Printer size={18} /> Cetak
					</Button>
					<a
						href={resolve('/app/laboran/sampel/[code]/status', { code: page.params.code! })}
						class="mt-2 flex h-11 items-center justify-center text-sm font-semibold text-primary"
					>
						Lihat Linimasa Status
					</a>
				</div>
			</div>
		</div>

		<BottomBar>
			<Button
				variant="outline"
				class="border-2 border-[#e8e8e8]! text-ink!"
				onclick={() => goto(resolve('/app/laboran'))}
			>
				Kembali ke Beranda
			</Button>
		</BottomBar>
	</div>
{/if}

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
