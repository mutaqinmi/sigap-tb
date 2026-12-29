<script lang="ts">
	import { resolve } from '$app/paths';
	import { Lock, User } from '@lucide/svelte';
	import { superForm } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import TextField from '#lib/components/TextField.svelte';
	import { loginSchema } from '#lib/schemas/auth.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// superForm takes the initial value once and tracks the form itself
	// svelte-ignore state_referenced_locally
	const { form, errors, message, submitting, enhance } = superForm(data.form, {
		validators: zod4Client(loginSchema)
	});

	function fill(demo: { username: string; password: string }) {
		$form.username = demo.username;
		$form.password = demo.password;
		$errors = {};
		$message = undefined;
	}
</script>

<svelte:head><title>Masuk · Sigap-TB</title></svelte:head>

<main class="flex min-h-dvh flex-col items-center justify-center space-y-4 px-5 py-8 md:bg-surface">
	<form method="POST" class="w-full max-w-sm space-y-4 md:max-w-md" use:enhance>
		<Card class="space-y-4 md:p-8">
			<div class="flex flex-col items-center text-center">
				<h1 class="text-xl font-bold">Sigap-TB</h1>
				<p class="text-sm text-muted">Masuk ke akun Anda</p>
			</div>

			{#if data.passwordChanged}
				<p role="status" class="rounded-field bg-primary-soft p-3 text-sm font-medium">
					Kata sandi berhasil diubah. Silakan masuk.
				</p>
			{/if}

			<TextField
				label="ID atau Username"
				name="username"
				icon={User}
				placeholder="Contoh: laboran"
				autocomplete="username"
				autocapitalize="none"
				bind:value={$form.username}
				error={$errors.username}
			/>
			<div>
				<TextField
					label="Kata sandi"
					name="password"
					type="password"
					icon={Lock}
					placeholder="Masukkan kata sandi"
					autocomplete="current-password"
					bind:value={$form.password}
					error={$errors.password}
				/>
				<a
					href={resolve('/lupa-sandi')}
					class="ml-auto flex min-h-11 w-fit items-center text-sm font-semibold text-primary underline-offset-2 hover:underline"
				>
					Lupa kata sandi?
				</a>
			</div>

			{#if $message}
				<p role="alert" class="rounded-field bg-red-50 p-3 text-sm font-medium text-red-700">
					{$message}
				</p>
			{/if}

			<Button type="submit" disabled={$submitting}>
				{$submitting ? 'Memproses…' : 'Masuk'}
			</Button>
		</Card>
	</form>

	<Card class="w-full max-w-sm md:max-w-md md:p-6">
		<h2 class="text-sm font-semibold">Akun Demo Cepat</h2>
		<p class="text-xs text-muted">Pilih peran untuk mengisi formulir, lalu tekan Masuk.</p>
		<div class="mt-3 flex flex-wrap gap-2 pb-1">
			{#each data.demos as demo (demo.username)}
				<button
					type="button"
					onclick={() => fill(demo)}
					aria-pressed={$form.username === demo.username}
					class={[
						'min-h-11 cursor-pointer rounded-lg border px-2 text-sm font-semibold',
						$form.username === demo.username
							? 'border-primary bg-primary-soft text-primary'
							: 'border-line bg-white hover:bg-primary-soft'
					]}
				>
					{demo.label}
				</button>
			{/each}
		</div>
	</Card>
</main>
