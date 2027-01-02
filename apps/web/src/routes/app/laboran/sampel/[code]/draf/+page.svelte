<script lang="ts">
	import { ArrowLeft, CircleCheck, Sparkles } from '@lucide/svelte';
	import { createQuery } from '@tanstack/svelte-query';
	import { api } from '#lib/api.ts';
	import { labRecord } from '#lib/queries/lab.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import QueryState from '#lib/components/QueryState.svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';

	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import { CATEGORIES } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	let { data, params }: PageProps = $props();
	const query = createQuery(() => labRecord(data.user, params.code));
	const record = $derived(query.data);
	let editing = $state<{ version: number; text: string } | null>(null);
	let confirming = $state(false);
	const write = useWrite(
		async (action: 'submit' | 'edit') => {
			const report = record?.report;
			if (!report) return;
			const url = '/reports/' + report.id;
			if (action === 'edit' && editing) {
				await api.put(url, { expected_version: editing.version, ai_draft: editing.text });
				editing = null;
			} else if (action === 'submit') {
				await api.post(url + '/submit', { expected_version: report.version });
			}
		},
		'reports',
		'specimens',
		'patients'
	);
	const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' });
	const clock = new Intl.DateTimeFormat('en-GB', { timeStyle: 'short', timeZone: 'Asia/Jakarta' });
	function age(birth: string | null | undefined, at: string) {
		if (!birth) return '—';
		return (
			Number(at.slice(0, 4)) -
			Number(birth.slice(0, 4)) -
			Number(at.slice(5) < birth.slice(5)) +
			' tahun'
		);
	}
	const fields = $derived.by(() => {
		if (!record?.result) return [];
		const { item, patient, result, check } = record;
		const collected = new Date(item.collected_at);
		return [
			['ID Pasien', record.patientCode],
			['Nama Pasien', patient?.name ?? '—'],
			['Usia Pasien', age(patient?.date_of_birth, result.exam_date)],
			['Metode Uji', result.method.toUpperCase()],
			['Kategori Sampel', CATEGORIES.find((c) => c.value === item.category)?.label ?? '—'],
			['Tanggal Pengambilan Sampel', date.format(collected)],
			['Waktu Pengambilan Sampel', clock.format(collected).replace(':', ' : ')],
			['Faskes Pengirim', record.originFacility],
			['Faskes Penerima/Pemeriksa', record.examiningFacility],
			['Tanggal Pemeriksaan Sampel', date.format(new Date(result.exam_date))],
			['Waktu Pemeriksaan Sampel', result.exam_time.slice(0, 5).replace(':', ' : ')],
			[
				'Penanggungjawab Lab',
				check.reviewers?.find((r) => r.id === result.reviewer_id)?.full_name ?? '—'
			]
		];
	});
</script>

<svelte:head><title>Draf Hasil Pemeriksaan · Sigap-TB</title></svelte:head>

<div
	class="relative mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl"
>
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/app/laboran/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Draf Hasil Pemeriksaan</h1>
	</header>

	{#if query.isError || !record}<QueryState {query} />{:else if record.report && record.result}
		{@const report = record.report}
		{@const sent = report.status === 'submitted' || report.status === 'final'}
		{@const content = report.final_content ?? report.edited_content ?? report.ai_draft ?? ''}
		<span
			class="mt-2 mb-5 inline-flex items-center gap-1.5 self-start rounded-full bg-[#e8edff] px-3 py-1 text-xs font-semibold text-[#2f4fb5]"
		>
			<Sparkles size={14} />
			{report.status === 'final'
				? 'Hasil Keluar'
				: report.edited_content
					? 'Disunting'
					: 'Disusun agent'}
		</span>

		<section class="draft rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
			<h2 class="px-2.5 py-1.5 text-sm font-semibold">Hasil Pemeriksaan</h2>
			<div class="rounded-[5px] border border-[#eaeaea] bg-white p-3.5">
				<div class="mb-4 flex items-center gap-4">
					<img
						src={resolve('/api/v1/[...path]', { path: 'specimens/' + record.item.id + '/qrcode' })}
						alt="QR sampel {record.item.qr_code}"
						class="size-20"
					/>
					<div>
						<p class="text-lg font-semibold">{record.item.qr_code}</p>
						<p class="text-sm text-primary">
							{record.result.result.replaceAll('_', ' ').toUpperCase()}
						</p>
					</div>
				</div>
				<dl class="grid grid-cols-2 gap-x-3 gap-y-3">
					{#each fields as [label, value], i (label)}
						<div class={[i >= 4 && 'col-span-2']}>
							<dt class="text-xs font-semibold text-neutral-500 uppercase">{label}</dt>
							<dd class="text-sm wrap-break-word" class:truncate={label === 'Hasil Alat'}>
								{value}
							</dd>
						</div>
					{/each}
					<div class="col-span-2">
						<dt class="text-xs font-semibold text-neutral-500 uppercase">Catatan</dt>
						<dd
							class={['text-sm wrap-break-word', !record.result.notes && 'text-neutral-400 italic']}
						>
							{record.result.notes ?? 'Tidak ada catatan tambahan'}
						</dd>
					</div>
				</dl>
				{#each record.attachments as file, i (file.id)}
					<a
						class="mt-3 block text-sm text-primary underline"
						download
						href={resolve('/api/v1/[...path]', {
							path: 'test-results/' + file.result_id + '/attachments/' + file.id
						})}
					>
						Unduh lampiran {i + 1}
					</a>
				{/each}
				{#if editing}
					<textarea
						aria-label="Isi draf"
						class="mt-4 w-full rounded-field border border-line p-3"
						rows="6"
						bind:value={editing.text}></textarea>
				{:else}<p class="mt-4 text-sm whitespace-pre-wrap">{content}</p>{/if}
			</div>
		</section>
		{#if report.status === 'returned'}<p class="mt-4 text-sm">
				Alasan pengembalian — {report.returned_reason}
			</p>{/if}
		{#if write.isError}<p role="alert" class="mt-3 text-sm text-red-700">
				Perubahan gagal. Periksa versi laporan terbaru.
			</p>{/if}
		<div class="mt-5 grid gap-3 pb-6">
			{#if sent}
				{#if report.status === 'submitted'}<p
						role="status"
						class="text-center text-sm text-primary"
					>
						<CircleCheck class="mx-auto" />Draf laporan berhasil dikirim untuk ditinjau
					</p>{/if}
				<Button onclick={() => goto(resolve('/app/laboran'))}>Kembali ke Beranda</Button>
			{:else if editing}
				<Button
					disabled={write.isPending || !editing.text.trim()}
					onclick={() => write.mutate('edit')}
				>
					Simpan perubahan
				</Button>
				<Button variant="outline" disabled={write.isPending} onclick={() => (editing = null)}>
					Batal
				</Button>
			{:else}
				<Button
					disabled={write.isPending || report.status === 'returned'}
					onclick={() => (confirming = true)}
				>
					Sahkan dan Kirim ke Peninjau
				</Button>
				<Button
					variant="outline"
					disabled={write.isPending}
					onclick={() => (editing = { version: report.version, text: content })}
				>
					Sunting
				</Button>
			{/if}
		</div>
	{:else}<a
			class="mt-6 text-primary"
			href={resolve('/app/laboran/sampel/[code]', { code: params.code })}
		>
			Buka detail sampel
		</a>{/if}
</div>
<Dialog open={confirming} label="Sahkan laporan?" onclose={() => (confirming = false)}>
	<h2 class="text-lg font-bold">Sahkan dan kirim laporan?</h2>
	<p class="mt-1 text-sm text-muted">Laporan tidak bisa disunting selama ditinjau.</p>
	<Button
		class="mt-5"
		disabled={write.isPending}
		onclick={() => {
			confirming = false;
			write.mutate('submit');
		}}
	>
		Ya, Kirim
	</Button>
	<Button variant="outline" class="mt-3" onclick={() => (confirming = false)}>Periksa Lagi</Button>
</Dialog>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.draft {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
