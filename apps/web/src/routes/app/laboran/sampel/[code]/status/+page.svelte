<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Countdown from '#lib/components/Countdown.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import Button from '#lib/components/Button.svelte';
	import { api } from '#lib/api.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import { tracking } from '#lib/queries/lab.ts';
	import QueryState from '#lib/components/QueryState.svelte';
	let { data, params }: PageProps = $props();
	const query = createQuery(() => tracking(data.user, params.code));
	const shipment = useWrite(
		async (action: 'propose' | 'approve' | 'dispatch') => {
			const record = query.data;
			if (!record?.outgoing) throw new Error('Pengiriman tidak tersedia.');
			if (action === 'propose') {
				await api.post('/sample-batches/proposals', { specimen_ids: [record.item.id] });
			} else {
				if (!record.pending) throw new Error('Pengiriman tidak ditemukan.');
				const path = '/sample-batches/' + record.pending.id;
				if (action === 'approve') await api.post(path + '/approval', { approved: true });
				else await api.post(path + '/dispatch', {});
			}
		},
		'specimens',
		'dashboard'
	);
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
			href={resolve('/app/laboran/sampel/[code]/qr', { code: page.params.code! })}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Status Sampel</h1>
	</header>

	{#if query.isError || !query.data}<QueryState {query} />{:else}
		{@const { item, facility, sender, moments, dispatched, outgoing, pending } = query.data}
		{@const steps = [
			[
				dispatched ? 'Pot Spesimen Dikirim' : 'Pot Spesimen Dikumpulkan',
				dispatched ? 'Perjalanan ke ' + facility : 'Tujuan ' + facility
			],
			['Pot Spesimen Diterima', 'Penerimaan di ' + facility],
			[
				item.status === 'tidak_layak' ? 'Spesimen Tidak Layak' : 'Pot Spesimen Diperiksa',
				item.status === 'tidak_layak' ? 'Pemeriksaan dihentikan' : 'Pemeriksaan di ' + facility
			],
			item.status === 'tidak_layak'
				? ['Sampel Ulang', moments[3] ? 'Pengambilan ulang sudah diajukan' : 'Menunggu permintaan']
				: ['Hasil Lab Keluar', moments[3] ? 'Hasil telah disahkan' : 'Menunggu pengesahan']
		]}
		<div class="mt-4 flex items-center justify-between rounded-card bg-[#eff3f2] p-5 shadow-card">
			<div>
				<p class="text-sm text-primary">Sisa waktu simpan</p>
				{#if item.storage_deadline_at}<Countdown
						deadline={Date.parse(item.storage_deadline_at)}
						class="mt-2 text-[28px] font-semibold"
					/>{:else}—{/if}
			</div>
			<figure class="text-center text-xs font-bold">
				<img
					src={resolve('/api/v1/[...path]', { path: 'specimens/' + item.id + '/qrcode' })}
					alt="QR Code sampel"
					class="size-20"
				/>
				<figcaption class="mt-1">{item.qr_code}</figcaption>
			</figure>
		</div>

		<section class="mt-4 space-y-2 rounded-field border border-line p-4 text-sm">
			<p>Faskes pengirim: <strong>{sender}</strong></p>
			<p>Faskes penerima/pemeriksa: <strong>{facility}</strong></p>
			{#if outgoing && item.status === 'dikumpulkan'}
				{#if shipment.isError}<p role="alert">
						Pengiriman gagal. Periksa waktu simpan dan muat ulang status.
					</p>{/if}
				{#if !pending}
					<Button disabled={shipment.isPending} onclick={() => shipment.mutate('propose')}>
						Ajukan pengiriman
					</Button>
				{:else if pending.specimen_ids?.length !== 1}
					<p>Spesimen tergabung dalam pengiriman bersama. Kelola melalui batch terkait.</p>
				{:else if pending.status === 'diusulkan'}
					<Button disabled={shipment.isPending} onclick={() => shipment.mutate('approve')}>
						Setujui pengiriman
					</Button>
				{:else}
					<Button disabled={shipment.isPending} onclick={() => shipment.mutate('dispatch')}>
						Konfirmasi pengiriman
					</Button>
				{/if}
			{:else if item.examining_cluster_id === data.user.cluster_id && (item.status === 'dalam_perjalanan' || (item.status === 'dikumpulkan' && item.origin_cluster_id === data.user.cluster_id))}
				<a
					class="block py-2 font-semibold text-primary"
					href={resolve('/app/laboran/sampel/[code]/kelayakan', { code: item.qr_code })}
				>
					Lanjut ke penerimaan
				</a>
			{/if}
		</section>
		<section class="mt-4 rounded-field border border-line bg-surface p-1">
			<h2 class="px-2 py-2 text-sm font-bold">Linimasa Status</h2>
			<ol class="rounded-field border border-line bg-white p-3">
				{#each steps as [title, note], index (title)}
					<li class="relative pb-5 pl-9 last:pb-0" style:animation-delay="{index * 90}ms">
						{#if index < steps.length - 1}
							<span class="absolute top-5 bottom-0 left-2.5 border-l border-dashed border-primary"
							></span>
						{/if}
						<span
							class={[
								'absolute top-0 left-0 size-5 rounded-full border-[6px] bg-white',
								moments[index] ? 'border-primary' : 'border-[#cbd4d1]'
							]}
						></span>
						{#if moments[index]}
							<span class="block text-xs text-muted">
								{stamp
									.format(Date.parse(moments[index]))
									.replace(' pukul ', ', ')
									.replace('.', ':')}
							</span>
						{/if}
						<span class="my-1 block font-medium text-primary">{title}</span>
						<span class="text-sm text-muted">{note}</span>
					</li>
				{/each}
			</ol>
		</section>{/if}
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
