<script lang="ts">
	import { resolve } from '$app/paths';
	import { api, type Schema } from '#lib/api.ts';
	import Button from '#lib/components/Button.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import { useWrite } from '#lib/queries/mutations.ts';
	import { ELIGIBILITY_CHECKS } from '#lib/specimens.ts';
	import { todayJakarta, nowJakarta } from '#lib/schemas/schedule.ts';
	import type { LabRecord } from '#lib/queries/lab.ts';
	let { record }: { record: LabRecord } = $props();
	const item = $derived(record.item);
	const report = $derived(record.report);
	const result = $derived(record.result);
	const path = $derived('/specimens/' + item.id);
	const write = useWrite(
		async (action: () => Promise<unknown>) => {
			await action();
		},
		'specimens',
		'dashboard',
		'reports'
	);
	const busy = $derived(write.isPending);
	let checks = $state<number[]>([]);
	let reason = $state('');
	let date = $state(todayJakarta());
	let time = $state(nowJakarta());
	let outcome = $state<Schema['TestResultStatus'] | ''>('');
	let amount = $state<Schema['TestResultQuantity'] | ''>('');
	let resistance = $state<Schema['RifampicinResistance'] | ''>('');
	let notes = $state('');
	let edit = $state<string | null>(null);
	let files = $state<FileList>();
	const field = 'mt-1 block w-full rounded-field border border-line bg-white p-3';
	const detected = $derived(
		outcome === 'positif' || outcome === 'trace' || outcome === 'rif_resisten'
	);
	const tcm = $derived(item.test_method === 'tcm');
	function assess(eligible: boolean) {
		const body: Schema['SpecimenEligibilityCreate'] = {
			eligible,
			container_intact: checks.includes(0),
			label_match: checks.includes(1),
			sufficient_volume: checks.includes(2),
			storage_compliant: checks.includes(3),
			rejection_reason: eligible ? null : reason.trim()
		};
		write.mutate(() => api.post(path + '/eligibility', body));
	}
	function saveResult(event: SubmitEvent) {
		event.preventDefault();
		if (!outcome || !item.test_method) return;
		const body: Schema['TestResultCreate'] = {
			specimen_id: item.id,
			exam_date: date,
			exam_time: time,
			method: tcm ? 'tcm' : 'bta',
			previous_attempt_id: result?.id ?? null,
			technical_outcome: outcome === 'invalid' ? 'invalid' : 'valid',
			result: outcome,
			mycobacterium_tuberculosis_indication:
				outcome === 'invalid' ? 'tidak valid' : detected ? 'terdeteksi' : 'tidak terdeteksi',
			quantity: detected && tcm && amount ? amount : null,
			rifampicin_resistance: detected && tcm && resistance ? resistance : null,
			notes: notes.trim() || null
		};
		write.mutate(() => api.post('/test-results', body), {
			onSuccess: () => {
				outcome = '';
				notes = '';
				amount = '';
				resistance = '';
			}
		});
	}
	function upload() {
		const file = files?.[0];
		if (!file || !result) return;
		const body = new FormData();
		body.append('file', file);
		const id = result.id;
		write.mutate(() => api.post('/test-results/' + id + '/attachments', body), {
			onSuccess: () => {
				files = undefined;
			}
		});
	}
</script>

{#if write.isError}<p role="alert" class="rounded-lg bg-red-50 p-3 text-sm text-red-800">
		Perubahan gagal. Periksa data dan status terbaru sebelum mencoba lagi.
	</p>{/if}
{#if item.status === 'dikumpulkan' || item.status === 'dalam_perjalanan'}
	<Button disabled={busy} onclick={() => write.mutate(() => api.post(path + '/receive', {}))}>
		Konfirmasi penerimaan spesimen
	</Button>
{:else if item.status === 'diterima'}
	<Panel title="Kelayakan spesimen">
		<div class="grid gap-3 text-sm">
			{#each ELIGIBILITY_CHECKS as label, i (label)}
				<label class="flex items-center gap-2">
					<input type="checkbox" value={i} bind:group={checks} />{label}
				</label>
			{/each}
			<Button
				disabled={busy || checks.length !== 4 || record.check.is_expired}
				onclick={() => assess(true)}
			>
				Simpan sebagai layak
			</Button>
			<label>Alasan penolakan<textarea class={field} bind:value={reason}></textarea></label>
			<Button variant="outline" disabled={busy || !reason.trim()} onclick={() => assess(false)}>
				Tolak spesimen
			</Button>
		</div>
	</Panel>
{:else if item.status === 'tidak_layak'}
	<Panel title="Spesimen tidak layak">
		<p>{record.check.latest_check?.rejection_reason}</p>
		{#if record.timeline.some((e) => e.action.includes('recollection'))}<p>
				Pengambilan ulang sudah diajukan.
			</p>{:else}
			<label>Alasan pengambilan ulang<textarea class={field} bind:value={reason}></textarea></label>
			<Button
				disabled={busy || !reason.trim()}
				onclick={() =>
					write.mutate(() => api.post(path + '/recollection', { reason: reason.trim() }))}
			>
				Ajukan pengambilan ulang
			</Button>
		{/if}
	</Panel>
{:else if item.status === 'layak'}
	<Button
		disabled={busy || record.check.is_expired}
		onclick={() => write.mutate(() => api.post(path + '/start-testing', {}))}
	>
		Mulai pemeriksaan
	</Button>
{:else if item.status === 'diuji'}
	<Panel title="Catat hasil pemeriksaan">
		<form class="grid gap-3 text-sm" onsubmit={saveResult}>
			{#if result}<p>Hasil sebelumnya {result.result}. Catat pemeriksaan ulang.</p>{/if}
			<div class="grid grid-cols-2 gap-3">
				<label>
					Tanggal<input required type="date" class={field} bind:value={date} max={todayJakarta()} />
				</label><label>
					Waktu WIB<input required type="time" class={field} bind:value={time} />
				</label>
			</div>
			<label>
				Hasil<select required class={field} bind:value={outcome}>
					<option value="">Pilih hasil</option><option value="positif">Positif</option><option
						value="negatif"
					>
						Negatif
					</option>
					{#if tcm}<option value="trace">Trace</option><option value="rif_resisten">
							Rifampisin resisten
						</option>{/if}
					<option value="invalid">Tidak valid</option>
				</select>
			</label>
			{#if tcm && detected}
				<label>
					Kuantitas<select class={field} bind:value={amount}>
						<option value="">Tidak dicatat</option>
						{#each ['trace', 'sangat_rendah', 'rendah', 'sedang', 'tinggi'] as v (v)}<option
								value={v}
							>
								{v.replace('_', ' ')}
							</option>{/each}
					</select>
				</label>
				<label>
					Resistensi rifampisin<select
						class={field}
						bind:value={resistance}
						required={outcome === 'rif_resisten'}
					>
						<option value="">Tidak dicatat</option><option value="terdeteksi">
							Terdeteksi
						</option><option value="tidak terdeteksi">Tidak terdeteksi</option><option
							value="indeterminate"
						>
							Indeterminate
						</option>
					</select>
				</label>
			{/if}
			<label>Catatan<textarea class={field} bind:value={notes}></textarea></label>
			<Button type="submit" disabled={busy || !item.test_method}>Simpan hasil</Button>
		</form>
	</Panel>
{/if}
{#if result}
	<Panel title="Hasil terakhir">
		<div class="grid gap-3 text-sm">
			<p>{result.exam_date} · {result.exam_time.slice(0, 5)} WIB · {result.method.toUpperCase()}</p>
			<p>
				{[result.result, result.quantity, result.rifampicin_resistance].filter(Boolean).join(' · ')}
			</p>
			{#if result.notes}<p>{result.notes}</p>{/if}
			{#each record.attachments as file, i (file.id)}
				<a
					class="text-primary underline"
					download
					href={resolve('/api/v1/[...path]', {
						path: 'test-results/' + file.result_id + '/attachments/' + file.id
					})}
				>
					Unduh lampiran {i + 1}
				</a>
			{/each}
			{#if !report || ['draft', 'diedit', 'returned'].includes(report.status)}
				<label>
					Lampiran PDF (maksimal 10 MiB)<input
						type="file"
						class={field}
						accept="application/pdf"
						bind:files
					/>
				</label>
				{#if files?.[0] && files[0].size > 10 * 1024 * 1024}<p role="alert">
						File terlalu besar.
					</p>{/if}
				<Button
					variant="outline"
					disabled={busy || !files?.[0] || files[0].size > 10 * 1024 * 1024}
					onclick={upload}
				>
					Unggah lampiran
				</Button>
			{/if}
			{#if !report && result.technical_outcome === 'valid'}
				<Button
					disabled={busy}
					onclick={() =>
						write.mutate(() => api.post('/reports/drafts', { test_result_id: result.id }))}
				>
					Buat draf laporan
				</Button>
			{/if}
		</div>
	</Panel>
{/if}
{#if report}
	<Panel title="Laporan pemeriksaan">
		<div class="grid gap-3 text-sm">
			{#if report.status === 'final'}<p class="whitespace-pre-wrap">{report.final_content}</p>
			{:else if report.status === 'submitted'}<p>Menunggu tinjauan dokter.</p>
				<p class="whitespace-pre-wrap">{report.edited_content ?? report.ai_draft}</p>
			{:else}
				{#if report.returned_reason}<p>Alasan pengembalian — {report.returned_reason}</p>{/if}
				<label>
					Isi draf<textarea
						class={field}
						rows="7"
						value={edit ?? report.edited_content ?? report.ai_draft ?? ''}
						oninput={(e) => (edit = e.currentTarget.value)}></textarea>
				</label>
				<Button
					disabled={busy || !edit?.trim()}
					variant="outline"
					onclick={() =>
						write.mutate(
							() =>
								api.put('/reports/' + report.id, {
									expected_version: report.version,
									ai_draft: edit
								}),
							{ onSuccess: () => (edit = null) }
						)}
				>
					Simpan perubahan
				</Button>
				<Button
					disabled={busy || edit !== null}
					onclick={() =>
						write.mutate(() =>
							api.post('/reports/' + report.id + '/submit', { expected_version: report.version })
						)}
				>
					Kirim untuk ditinjau dokter
				</Button>
			{/if}
		</div>
	</Panel>
{/if}
<a
	class="block text-center text-primary underline"
	href={resolve('/app/laboran/sampel/[code]/qr', { code: item.qr_code })}
>
	Lihat dan cetak QR
</a>
