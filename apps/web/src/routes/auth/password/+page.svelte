<script lang="ts">
	import Button from '#lib/components/Button.svelte';
	import { usePasswordChange } from '#lib/queries/session.ts';
	const change = usePasswordChange();
	let current = $state('');
	let next = $state('');
</script>

<svelte:head><title>Ubah kata sandi · Sigap-TB</title></svelte:head>
<main class="mx-auto max-w-md p-6">
	<form
		method="POST"
		onsubmit={(e) => {
			e.preventDefault();
			change.mutate({ current_password: current, new_password: next });
		}}
		class="space-y-5"
	>
		<h1 class="text-xl font-bold">Ubah kata sandi</h1>
		<label class="block">
			Kata sandi saat ini<input
				class="block w-full rounded-lg border p-3"
				type="password"
				required
				name="current_password"
				bind:value={current}
				autocomplete="current-password"
			/>
		</label>
		<label class="block">
			Kata sandi baru (minimal 12 karakter)<input
				class="block w-full rounded-lg border p-3"
				type="password"
				required
				minlength="12"
				name="new_password"
				bind:value={next}
				autocomplete="new-password"
			/>
		</label>
		{#if change.isError}<p role="alert">
				Gagal mengubah kata sandi. Periksa sandi saat ini dan pilih sandi baru yang berbeda.
			</p>{/if}
		<Button type="submit" disabled={change.isPending}>Simpan dan masuk kembali</Button>
	</form>
</main>
