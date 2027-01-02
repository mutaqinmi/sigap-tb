<script lang="ts">
	import { resolve } from '$app/paths';
	import { useQueryClient } from '@tanstack/svelte-query';
	import { api, type Schema } from '#lib/api.ts';
	import { sessionChanged, useLogout } from '#lib/queries/session.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const client = useQueryClient();
	const logout = useLogout();
	let pending = $state(false);
	let failed = $state(false);
	async function confirmUser(event: SubmitEvent) {
		event.preventDefault();
		if (!choice || pending || logout.isPending) return;
		pending = true;
		failed = false;
		try {
			await api.post('/auth/confirm-user', {
				is_companion: choice === 'pendamping'
			} satisfies Schema['SessionChoice']);
			sessionChanged(client);
			window.location.replace(resolve('/app/pasien'));
		} catch {
			failed = true;
			pending = false;
		}
	}

	const options = [
		{ value: 'pasien', label: 'Saya Pasien', hint: 'Untuk diri sendiri' },
		{ value: 'pendamping', label: 'Saya Pendamping', hint: 'Membantu atau mewakili pasien' }
	];

	let choice = $state('');
</script>

<svelte:head><title>Siapa yang menggunakan? · Sigap-TB</title></svelte:head>

<main class="flex min-h-dvh items-center justify-center px-10 py-8">
	<form method="POST" class="w-full max-w-sm" onsubmit={confirmUser}>
		<fieldset disabled={pending || logout.isPending} class="choices grid gap-5">
			<legend class="mx-auto mb-7 max-w-72 text-center text-xl font-semibold text-black">
				Siapa yang menggunakan aplikasi?
				<span class="mt-2 block text-sm font-normal text-muted">Akun pasien · {data.name}</span>
			</legend>

			{#each options as option (option.value)}
				<label
					class="flex cursor-pointer items-center gap-4 rounded-lg border border-transparent bg-white px-4 py-3.5 shadow-[0_1px_8px_rgb(0_0_0/0.06)] transition-[background-color,border-color,scale] active:scale-[0.98] has-checked:border-primary has-checked:bg-[#e6f3f7] has-checked:shadow-[0_3px_8px_rgb(0_0_0/0.16)] motion-reduce:transition-none"
				>
					<input
						type="radio"
						required
						name="user"
						value={option.value}
						bind:group={choice}
						class="size-[18px] shrink-0 cursor-pointer appearance-none rounded-full border border-[#e5e5e5] bg-white transition-[border-width,border-color] checked:border-[5px] checked:border-primary motion-reduce:transition-none"
					/>
					<span>
						<span class="block text-sm font-semibold text-black">{option.label}</span>
						<span class="block text-xs text-muted">{option.hint}</span>
					</span>
				</label>
			{/each}
		</fieldset>

		{#if failed || logout.isError}<p role="alert" class="mt-4 text-sm text-red-700">
				Permintaan gagal. Muat ulang halaman dan coba lagi.
			</p>{/if}
		<button
			disabled={!choice || pending || logout.isPending}
			type="submit"
			class="mt-8 h-[46px] w-full cursor-pointer rounded-full bg-primary text-sm font-semibold text-white disabled:opacity-50"
		>
			Lanjutkan
		</button>
		<button
			type="button"
			class="mt-3 h-11 w-full text-sm font-semibold text-muted"
			disabled={pending || logout.isPending}
			onclick={() => logout.mutate()}
		>
			Keluar
		</button>
	</form>
</main>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.choices > :global(*) {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
