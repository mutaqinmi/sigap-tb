<script lang="ts">
	import { isAxiosError } from 'axios';
	let { query }: { query: { isError: boolean; error: unknown; refetch: () => Promise<unknown> } } =
		$props();
	const status = $derived(isAxiosError(query.error) ? query.error.response?.status : undefined);
</script>

<div class="mx-auto max-w-md py-10 text-center text-sm">
	{#if query.isError}
		<p role="alert">
			{status === 404
				? 'Data tidak ditemukan.'
				: status === 403
					? 'Akses ditolak.'
					: 'Data gagal dimuat.'}
		</p>
		<button type="button" class="mt-3 font-bold text-primary" onclick={() => void query.refetch()}>
			Coba lagi
		</button>
	{:else}<p role="status">Memuat data…</p>{/if}
</div>
