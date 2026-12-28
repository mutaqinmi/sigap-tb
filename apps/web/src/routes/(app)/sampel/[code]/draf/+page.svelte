<script lang="ts">
	import { ArrowLeft, CircleCheck, Sparkles } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import { CATEGORIES, periodLabel, QUANTITY_OPTIONS, RIFAMPICIN_OPTIONS } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	let pending = $state(false);
	let success = $state(false);
	let confirming = $state(false);

	const sent = $derived(Boolean(data.result.approvedAt));

	function edit() {
		const detail = resolve('/(app)/sampel/[code]', { code: data.specimen.code });
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- resolved above
		void goto(`${detail}?sunting`);
	}

	const timeZone = 'Asia/Jakarta';
	const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone });
	const time = new Intl.DateTimeFormat('en-GB', { timeStyle: 'short', timeZone });
	const clock = (value: number) => time.format(value).replace(':', ' : ');
	const labelOf = (options: { value: string; label: string }[], value?: string) =>
		options.find((option) => option.value === value)?.label ?? '-';

	// The result is shown exactly as entered, without any conclusion about the disease
	// The last value tells whether the field shares its row
	const fields = $derived<[string, string, boolean?][]>([
		['ID Pasien', data.specimen.nik],
		['Nama Pasien', data.patient?.name ?? '-', true],
		['Usia Pasien', data.patient ? `${data.patient.age} tahun` : '-', true],
		['Metode Uji', data.specimen.testMethod, true],
		[
			'Kategori Sampel',
			CATEGORIES.find((item) => item.value === data.specimen.category)!.label,
			true
		],
		['Periode Pemeriksaan', periodLabel(data.specimen)],
		['Tanggal Pengambilan Sampel', date.format(data.specimen.collectedAt)],
		['Waktu Pengambilan Sampel', clock(data.specimen.collectedAt)],
		['Faskes Asal', data.specimen.originFacility],
		['Faskes Pemeriksa', data.specimen.examiningFacility],
		['Tanggal Pemeriksaan Sampel', date.format(data.result.examinedAt)],
		['Waktu Pemeriksaan Sampel', clock(data.result.examinedAt)],
		['Penanggungjawab Lab', data.result.supervisor],
		['Hasil Alat', data.result.fileName ?? 'Tidak ada file'],
		['Kuantitas', labelOf(QUANTITY_OPTIONS, data.result.quantity)],
		['Resistensi Rifampisin', labelOf(RIFAMPICIN_OPTIONS, data.result.rifampicin)]
	]);
</script>

<svelte:head><title>Draf Hasil Pemeriksaan · Sigap-TB</title></svelte:head>

<div
	class="relative mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl"
>
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/(app)/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Draf Hasil Pemeriksaan</h1>
	</header>

	<span
		class="mt-2 mb-5 inline-flex items-center gap-1.5 rounded-full bg-[#e8edff] px-3 py-1 text-xs font-semibold text-[#2f4fb5]"
	>
		<Sparkles size={14} /> Disusun agent
	</span>

	<section class="draft rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
		<h2 class="px-2.5 py-1.5 text-sm font-semibold">Hasil Pemeriksaan</h2>
		<div class="rounded-[5px] border border-[#eaeaea] bg-white p-3.5">
			<div class="mb-4 flex items-center gap-4">
				<img src={page.data.qr} alt="QR sampel {data.specimen.code}" class="size-20" />
				<div>
					<p class="text-lg font-semibold">{data.patient?.name ?? data.specimen.nik}</p>
					<p class="text-sm text-primary">{data.specimen.code}</p>
				</div>
			</div>
			<dl class="grid grid-cols-2 gap-x-3 gap-y-3">
				{#each fields as [label, value, half] (label)}
					<div class={[!half && 'col-span-2']}>
						<dt class="text-xs font-semibold text-neutral-500 uppercase">{label}</dt>
						<dd class="text-sm wrap-break-word" class:truncate={label === 'Hasil Alat'}>{value}</dd>
					</div>
				{/each}
				<div class="col-span-2">
					<dt class="text-xs font-semibold text-neutral-500 uppercase">Catatan</dt>
					<dd class={['text-sm wrap-break-word', !data.result.notes && 'text-neutral-400 italic']}>
						{data.result.notes ?? 'Tidak ada catatan tambahan'}
					</dd>
				</div>
			</dl>
		</div>
	</section>

	<div class="pb-6">
		{#if form && 'message' in form}
			<p role="alert" class="mt-3 text-sm text-red-700">{form.message}</p>
		{/if}
	</div>

	<BottomBar>
		{#if sent}
			<Button onclick={() => goto(resolve('/(app)/[section]', { section: 'beranda' }))}>
				Kembali ke Beranda
			</Button>
		{:else}
			<Button
				type="button"
				variant="outline"
				class="w-1/3! shrink-0 border-2"
				disabled={pending}
				onclick={edit}
			>
				Sunting
			</Button>
			<Button type="button" disabled={pending} onclick={() => (confirming = true)}>
				Sahkan dan Kirim
			</Button>
		{/if}
	</BottomBar>
</div>

<Dialog open={confirming} label="Sahkan laporan?" onclose={() => (confirming = false)}>
	<h2 class="text-lg font-bold">Sahkan dan kirim laporan?</h2>
	<p class="mt-1 text-sm text-muted">Setelah dikirim, hasil tidak bisa disunting lagi.</p>
	<form
		method="POST"
		action="?/approve"
		class="mt-5"
		use:enhance={() => {
			pending = true;
			return async ({ result, update }) => {
				await update();
				pending = false;
				confirming = false;
				success = result.type === 'success';
			};
		}}
	>
		<Button type="submit" disabled={pending}>Ya, Kirim</Button>
	</form>
	<Button variant="outline" class="mt-3 border-2" onclick={() => (confirming = false)}>
		Periksa Lagi
	</Button>
</Dialog>

<Dialog open={success} label="Laporan terkirim" onclose={() => (success = false)}>
	<CircleCheck size={52} class="mx-auto text-emerald-600" />
	<h2 class="mt-3 text-lg font-bold">Laporan terkirim</h2>
	<p class="mt-1 text-sm text-muted">Draf laporan berhasil dikirim untuk ditinjau.</p>
	<Button class="mt-5" onclick={() => goto(resolve('/(app)/[section]', { section: 'beranda' }))}>
		Kembali ke Beranda
	</Button>
	<Button variant="outline" class="mt-3 border-2" onclick={() => (success = false)}>
		Lihat Laporan
	</Button>
</Dialog>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.draft {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
