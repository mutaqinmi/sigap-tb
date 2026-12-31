<script lang="ts">
	import { ArrowLeft, Mail, User, UserCog } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { superForm } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import TextField from '#lib/components/TextField.svelte';
	import { forgotSchema } from '#lib/schemas/auth.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// superForm takes the initial value once and tracks the form itself
	// svelte-ignore state_referenced_locally
	const { form, errors, message, submitting, enhance } = superForm(data.form, {
		validators: zod4Client(forgotSchema),
		resetForm: false
	});

	const METHODS = [
		{ value: 'email', title: 'Lewat email', note: 'Buat sandi baru sendiri', icon: Mail },
		{
			value: 'programer',
			title: 'Lewat Programer TB',
			note: 'Terima sandi sementara',
			icon: UserCog
		}
	] as const;
</script>

<svelte:head><title>Lupa kata sandi · Sigap-TB</title></svelte:head>

<main class="flex min-h-dvh items-center justify-center px-5 py-8 md:bg-surface">
	<Card class="w-full max-w-sm space-y-4 md:max-w-md md:p-8">
		<h1 class="text-xl font-bold">Lupa kata sandi</h1>
		<p>Hubungi administrator fasilitas kesehatan untuk meminta kata sandi sementara.</p>
		<a class="font-semibold text-primary" href={resolve('/auth/login')}>Kembali ke halaman masuk</a>
	</Card>
	{#if import.meta.env.DEV}
		<form method="POST" class="w-full max-w-sm md:max-w-md" use:enhance>
			<Card class="space-y-4 md:p-8">
				<div class="text-center">
					<h1 class="text-xl font-bold">Lupa kata sandi</h1>
					<p class="text-sm text-muted">Simulasi lokal. Tidak mengubah kata sandi akun API.</p>
				</div>

				<fieldset class="grid gap-2">
					<legend class="sr-only">Cara mengatur ulang</legend>
					{#each METHODS as method (method.value)}
						<label
							class="flex cursor-pointer items-center gap-3 rounded-field border border-line p-3 shadow-sm transition has-checked:border-primary has-checked:bg-primary-soft has-focus-visible:outline-2 has-focus-visible:outline-primary"
						>
							<input
								type="radio"
								name="method"
								value={method.value}
								bind:group={$form.method}
								onchange={() => ($message = undefined)}
								class="sr-only"
							/>
							<span class="text-primary"><method.icon size={22} /></span>
							<span>
								<span class="block text-sm font-bold">{method.title}</span>
								<span class="block text-xs text-muted">{method.note}</span>
							</span>
						</label>
					{/each}
				</fieldset>

				<TextField
					label="Username"
					name="username"
					icon={User}
					placeholder="Contoh: laboran"
					autocomplete="username"
					autocapitalize="none"
					bind:value={$form.username}
					error={$errors.username}
				/>

				{#if $message}
					<div role="status" class="rise rounded-field bg-primary-soft p-3 text-sm">
						{#if $message.method === 'email'}
							<p class="font-bold">Mode demo: email tidak benar-benar dikirim.</p>
							{#if $message.token}
								<!-- eslint-disable svelte/no-navigation-without-resolve -->
								<a
									href="{resolve('/auth/lupa-sandi/reset')}?token={$message.token}"
									class="mt-1 inline-flex min-h-11 items-center font-semibold text-primary underline"
								>
									Buka tautan reset (berlaku 15 menit)
								</a>
								<!-- eslint-enable svelte/no-navigation-without-resolve -->
							{:else}
								<p class="mt-1">Tidak ada akun dengan username tersebut.</p>
							{/if}
						{:else}
							<p class="font-bold">Permintaan dicatat (demo).</p>
							<p class="mt-1">
								Hubungi Programer TB di faskes Anda untuk verifikasi dan menerima sandi sementara.
							</p>
						{/if}
					</div>
				{/if}

				<Button type="submit" disabled={$submitting}>
					{$form.method === 'email' ? 'Kirim tautan reset' : 'Ajukan reset'}
				</Button>

				<a
					href={resolve('/auth/login')}
					class="flex min-h-11 items-center justify-center gap-1.5 text-sm font-semibold text-primary"
				>
					<ArrowLeft size={18} /> Kembali ke halaman masuk
				</a>
			</Card>
		</form>
	{/if}
</main>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.3s ease-out backwards;
		}
	}
</style>
