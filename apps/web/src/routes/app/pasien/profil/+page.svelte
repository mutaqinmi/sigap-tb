<script lang="ts">
	import { ArrowRight, FileText, Lock, LogOut } from '@lucide/svelte';
	import { profileView } from '#lib/profile.ts';
	import { useLogout } from '#lib/queries/session.ts';
	import { resolve } from '$app/paths';
	import avatar from '#lib/assets/patient/avatar.png';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const profile = $derived(profileView(data.user));
	const logout = useLogout();

	const box = 'overflow-hidden rounded-lg border border-[#eaeaea] bg-[#f6f6f6]';
	const row =
		'flex h-13 w-full items-center gap-4 px-5 text-sm transition-colors active:bg-[#ececec]';
</script>

<svelte:head><title>Profil · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md md:max-w-3xl">
	<h1 class="pt-2 pb-7 text-center text-xl font-semibold">Profil</h1>

	<div class="profile grid items-start gap-7 md:grid-cols-[2fr_3fr]">
		<div class="flex flex-col items-center text-center">
			<div class="size-14 overflow-hidden rounded-full shadow-[0_2px_8px_rgb(0_0_0/0.08)]">
				<img src={avatar} alt="" class="size-full object-cover" />
			</div>
			<p class="pt-6 text-xl font-semibold">{profile.name}</p>
			<p class="text-sm text-muted">{profile.subtitle}</p>
		</div>

		<div class="grid gap-4">
			<section class="{box} p-[3px]">
				<h2 class="px-2.5 py-1.5 text-sm leading-6 font-semibold">Data Akun</h2>
				<dl class="divide-y divide-[#eeeeee] rounded-[5px] border border-[#eaeaea] bg-white">
					{#each profile.rows as item (item.label)}
						<div class="flex min-h-12 items-center justify-between gap-4 px-4 text-sm">
							<dt class="text-neutral-500">{item.label}</dt>
							<dd class="text-right break-all">{item.value}</dd>
						</div>
					{/each}
				</dl>
			</section>

			<nav aria-label="Pengaturan akun" class="{box} divide-y divide-[#eaeaea]">
				<!-- eslint-disable svelte/no-navigation-without-resolve -- query string is appended to a resolved route -->
				<a href={`${resolve('/app/pasien/profil/data-kesehatan')}?from=profil`} class={row}>
					<FileText size={20} />
					<span class="flex-1">Data Kesehatan Awal</span>
					<span class="flex size-[26px] items-center justify-center rounded-full bg-white">
						<ArrowRight size={14} />
					</span>
				</a>
				<!-- eslint-enable svelte/no-navigation-without-resolve -->

				{#if !data.user.is_companion}
					<a href={resolve('/auth/password')} class={row}>
						<Lock size={20} />
						<span class="flex-1">Ubah Kata Sandi</span>
						<span class="flex size-[26px] items-center justify-center rounded-full bg-white">
							<ArrowRight size={14} />
						</span>
					</a>{/if}
			</nav>

			<form
				class={box}
				onsubmit={(event) => {
					event.preventDefault();
					logout.mutate();
				}}
			>
				{#if logout.isError}<p role="alert">Gagal keluar. Coba lagi.</p>{/if}
				<button
					disabled={logout.isPending}
					type="submit"
					class={[row, 'cursor-pointer text-[#d40000]']}
				>
					<LogOut size={20} /> Keluar Akun
				</button>
			</form>
		</div>
	</div>
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.profile > :global(*),
		.profile > div > :global(*) {
			animation: rise 0.35s ease-out backwards;
		}

		.profile > div > :global(:nth-child(2)) {
			animation-delay: 0.06s;
		}

		.profile > div > :global(:nth-child(3)) {
			animation-delay: 0.12s;
		}
	}
</style>
