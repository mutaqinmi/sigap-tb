<script lang="ts">
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import NewPassword from '#lib/components/staff/NewPassword.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	let confirming = $state(false);
	let sending = $state(false);
	let password = $state('');

	const account = $derived(data.account);
	const list = $derived(
		`${resolve('/app/programer/kelola-akses')}${account.kind === 'laboran' ? '?tab=laboran' : ''}`
	);
</script>

<svelte:head><title>Detail Akun · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md md:max-w-xl">
	<PageHeader title="Detail Akun" back={list} />

	<p class="mt-4 text-center font-semibold break-words text-primary">{account.name}</p>

	<div class="mt-3">
		<Panel title="Data Akun">
			<dl class="-m-2.5 divide-y divide-[#eeeeee]">
				{#each account.rows as row (row.label)}
					<div class="flex min-h-12 items-center justify-between gap-4 px-4 text-sm">
						<dt class="shrink-0 text-neutral-500">{row.label}</dt>
						<dd class="min-w-0 text-right break-all">{row.value}</dd>
					</div>
				{/each}
			</dl>
		</Panel>
	</div>

	{#if form?.failed}<p role="alert">Kata sandi gagal dibuat. Silakan coba lagi.</p>{/if}
	<Button class="mt-6" onclick={() => (confirming = true)}>Buat Kata Sandi Acak</Button>
</div>

<Dialog open={confirming} label="Konfirmasi kata sandi baru" onclose={() => (confirming = false)}>
	<h2 class="text-lg font-bold">Buat kata sandi baru?</h2>
	<p class="mt-1 text-sm">
		Kata sandi <strong>{account.name}</strong> lama tidak akan bisa dipakai lagi.
	</p>
	<form
		method="POST"
		action="?/password"
		use:enhance={() => {
			sending = true;
			return async ({ result, update }) => {
				sending = false;
				confirming = false;
				if (result.type === 'success' && typeof result.data?.password === 'string') {
					password = result.data.password;
				}
				// Reloads the account, or shows the error page
				await update();
			};
		}}
	>
		<Button type="submit" class="mt-5" disabled={sending}>Buat Kata Sandi Baru</Button>
	</form>
	<button
		type="button"
		onclick={() => (confirming = false)}
		class="mt-1 h-11 w-full cursor-pointer text-sm font-semibold text-muted"
	>
		Batal
	</button>
</Dialog>

<NewPassword {password} name={account.name} ondone={() => (password = '')} />
