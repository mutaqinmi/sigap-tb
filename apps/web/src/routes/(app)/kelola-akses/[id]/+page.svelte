<script lang="ts">
	import { Check, Copy } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let confirming = $state(false);
	let sending = $state(false);
	let password = $state('');
	let copied = $state<boolean>();

	const account = $derived(data.account);
	const list = $derived(
		`${resolve('/(app)/kelola-akses')}${account.kind === 'laboran' ? '?tab=laboran' : ''}`
	);

	async function copy() {
		try {
			await navigator.clipboard.writeText(password);
			copied = true;
		} catch {
			// The clipboard is unavailable outside https and localhost
			copied = false;
		}
	}

	function done() {
		password = '';
		copied = undefined;
	}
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

<Dialog open={Boolean(password)} label="Kata sandi baru" onclose={done}>
	<h2 class="text-lg font-bold">Password berhasil dibuat</h2>
	<p class="mt-1 text-sm">Berikan kepada <strong>{account.name}</strong></p>
	<div class="mt-5 flex items-center gap-2 rounded-field bg-primary-soft py-2 pr-2 pl-4">
		<output class="min-w-0 flex-1 text-xl font-semibold tracking-widest break-all text-primary">
			{password}
		</output>
		<button
			type="button"
			onclick={copy}
			aria-label="Salin kata sandi"
			class="flex size-11 shrink-0 cursor-pointer items-center justify-center text-primary"
		>
			{#if copied}<Check size={20} />{:else}<Copy size={20} />{/if}
		</button>
	</div>
	<p role="status" class="mt-2 min-h-4 text-xs text-muted">
		{#if copied}Tersalin.{:else if copied === false}Tidak bisa menyalin, catat manual.{/if}
	</p>
	<Button class="mt-3" onclick={done}>Selesai</Button>
</Dialog>
