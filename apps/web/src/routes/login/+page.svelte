<script lang="ts">
	import { enhance } from '$app/forms';
	import { Lock, User } from '@lucide/svelte';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import TextField from '#lib/components/TextField.svelte';
	import type { PageProps } from './$types';

	let { form }: PageProps = $props();

	let submitting = $state(false);

	const demoAccounts = [
		{ username: 'laboran01', label: 'Laboran01' },
		{ username: 'dokter12', label: 'Dokter12' },
		{ username: 'pasien011', label: 'Pasien011' }
	];
</script>

<svelte:head><title>Masuk · Sigap-TB</title></svelte:head>

<main class="flex min-h-dvh items-center justify-center px-5 py-8 lg:bg-surface">
	<form
		method="POST"
		action="?/login"
		class="w-full max-w-sm space-y-4"
		use:enhance={() => {
			submitting = true;
			return async ({ update }) => {
				await update({ reset: false });
				submitting = false;
			};
		}}
	>
		<Card class="space-y-4 lg:p-6">
			<div class="flex flex-col items-center text-center">
				<h1 class="text-xl font-bold">Sigap-TB</h1>
				<p class="text-sm text-muted">Masuk ke akun Anda</p>
			</div>

			<TextField
				label="ID atau Username"
				name="username"
				icon={User}
				placeholder="Contoh: laboran01"
				autocomplete="username"
				autocapitalize="none"
				value={form?.username ?? ''}
				required
			/>
			<TextField
				label="Kata sandi"
				name="password"
				type="password"
				icon={Lock}
				placeholder="Masukkan kata sandi"
				autocomplete="current-password"
				required
			/>

			{#if form?.message}
				<p role="alert" class="text-sm font-medium text-red-700">{form.message}</p>
			{/if}

			<Button type="submit" disabled={submitting}>{submitting ? 'Memproses…' : 'Masuk'}</Button>
		</Card>

		<Card>
			<h2 class="text-sm font-semibold">Akun Demo Cepat</h2>
			<div class="mt-2 flex flex-wrap gap-2">
				{#each demoAccounts as account (account.username)}
					<button
						type="submit"
						name="demo"
						value={account.username}
						formaction="?/demo"
						formnovalidate
						class="min-h-11 cursor-pointer rounded-field border border-line bg-surface px-3 text-sm hover:bg-primary-soft"
					>
						{account.label}
					</button>
				{/each}
			</div>
		</Card>
	</form>
</main>