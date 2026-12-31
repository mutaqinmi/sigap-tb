<script lang="ts">
	import { resolve } from '$app/paths';
	import { Lock, User } from '@lucide/svelte';
	import { setMessage, superForm } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import TextField from '#lib/components/TextField.svelte';
	import { loginSchema } from '#lib/schemas/auth.ts';
	import type { PageProps } from './$types';
	import { createMutation, useQueryClient } from '@tanstack/svelte-query';
	import { api, type Schema } from '#lib/api.ts';
	import { sessionChanged } from '#lib/queries/session.ts';
	import { isAxiosError } from 'axios';

	let { data }: PageProps = $props();

	const client = useQueryClient();
	const loginMutation = createMutation(() => ({
		mutationFn: async (payload: Schema['UserLogin']) => {
			try {
				const res = await api.post<Schema['LoginResponse']>('/auth/login', payload);
				return res.data;
			} catch (error) {
				if (isAxiosError(error) && error.response?.status === 401) {
					throw new Error('Username atau kata sandi salah.', { cause: error });
				}

				throw new Error('Terjadi kesalahan saat masuk.', { cause: error });
			}
		}
	}));

	// svelte-ignore state_referenced_locally
	const { form, errors, message, submitting, enhance } = superForm(data.form, {
		SPA: true,
		validators: zod4Client(loginSchema),
		async onUpdate({ form }) {
			if (!form.valid) return;

			try {
				await loginMutation.mutateAsync(form.data);

				sessionChanged(client);
				window.location.replace(resolve('/app'));
			} catch (error) {
				const errorMessage =
					error instanceof Error ? error.message : 'Terjadi kesalahan saat masuk.';
				setMessage(form, errorMessage);
			}
		}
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
					href={resolve('/auth/lupa-sandi')}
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

	{#if data.demos.length}<Card class="w-full max-w-sm md:max-w-md md:p-6">
			<h2 class="text-sm font-semibold">Akun Demo Cepat</h2>
			<p class="text-xs text-muted">Hanya untuk pengembangan. Akun harus tersedia di API.</p>
			<div class="mt-3 flex flex-wrap gap-2 pb-1">
				{#each data.demos as demo (demo.username)}
					<button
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
		</Card>{/if}
</main>
