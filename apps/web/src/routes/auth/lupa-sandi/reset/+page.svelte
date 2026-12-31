<script lang="ts">
	import { Lock } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { superForm } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import TextField from '#lib/components/TextField.svelte';
	import { resetSchema } from '#lib/schemas/auth.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// superForm takes the initial value once and tracks the form itself
	// svelte-ignore state_referenced_locally
	const { form, errors, message, submitting, enhance } = superForm(data.form, {
		validators: zod4Client(resetSchema)
	});
</script>

<svelte:head><title>Kata sandi baru · Sigap-TB</title></svelte:head>

<main class="flex min-h-dvh items-center justify-center px-5 py-8 md:bg-surface">
	<form
		method="POST"
		action="?token={page.url.searchParams.get('token') ?? ''}&/save"
		class="w-full max-w-sm md:max-w-md"
		use:enhance
	>
		<Card class="space-y-4 md:p-8">
			<div class="text-center">
				<h1 class="text-xl font-bold">Kata sandi baru</h1>
				{#if data.username}
					<p class="text-sm text-muted">Untuk akun {data.username}</p>
				{/if}
			</div>

			{#if data.username}
				<TextField
					label="Kata sandi baru"
					name="password"
					type="password"
					icon={Lock}
					placeholder="Minimal 8 karakter"
					autocomplete="new-password"
					bind:value={$form.password}
					error={$errors.password}
				/>
				<TextField
					label="Ulangi kata sandi"
					name="confirm"
					type="password"
					icon={Lock}
					placeholder="Ketik ulang kata sandi"
					autocomplete="new-password"
					bind:value={$form.confirm}
					error={$errors.confirm}
				/>
				{#if $message}
					<p role="alert" class="rounded-field bg-red-50 p-3 text-sm font-medium text-red-700">
						{$message}
					</p>
				{/if}
				<Button type="submit" disabled={$submitting}>Simpan kata sandi</Button>
			{:else}
				<p role="alert" class="rounded-field bg-red-50 p-3 text-sm font-medium text-red-700">
					Tautan tidak berlaku atau sudah kedaluwarsa.
				</p>
				<a
					href={resolve('/auth/lupa-sandi')}
					class="flex min-h-11 items-center justify-center text-sm font-semibold text-primary"
				>
					Ajukan reset lagi
				</a>
			{/if}
		</Card>
	</form>
</main>
