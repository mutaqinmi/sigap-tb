<script lang="ts">
	import { resolve } from '$app/paths';
	import { api } from '#lib/api.ts';
	import Button from '#lib/components/Button.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import { useWrite } from '#lib/queries/mutations.ts';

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

	let reason = $state('');

	let files = $state<FileList>();
	const field = 'mt-1 block w-full rounded-field border border-line bg-white p-3';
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
{#if item.status === 'tidak_layak'}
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
{/if}
{#if result}
	<Panel title="Hasil terakhir">
		<div class="grid gap-3 text-sm">
			<p>{result.exam_date} · {result.exam_time.slice(0, 5)} WIB · {result.method.toUpperCase()}</p>
			<p>
				{[
					result.technical_outcome === 'valid' ? result.result : result.technical_outcome,
					result.quantity,
					result.rifampicin_resistance
				]
					.filter(Boolean)
					.join(' · ')}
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
