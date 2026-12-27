<script lang="ts">
	import { ArrowRight, FileText, Lock, LogOut } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import avatar from '#lib/assets/patient/avatar.png';
	import PageTitle from '#lib/components/patient/PageTitle.svelte';
	import type { patientProfile } from '#lib/server/dummy/patientProfile.ts';

	let { data }: { data: ReturnType<typeof patientProfile> } = $props();

	const row =
		'flex h-13 w-full items-center gap-4 px-5 text-sm transition-colors active:bg-[#ececec]';
</script>

<div class="mx-auto max-w-md">
	<PageTitle title="Profil" />

	<div class="rise flex flex-col items-center text-center">
		<div class="relative size-14 overflow-hidden rounded-full shadow-[0_2px_8px_rgb(0_0_0/0.08)]">
			<img src={avatar} alt="" class="size-full object-cover" />
		</div>
		<p class="pt-6 text-xl font-semibold">{data.name}</p>
		<p class="text-sm text-muted">{data.diagnosis}</p>
	</div>

	<section
		class="rise mt-7 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-[3px]"
		style:animation-delay="0.06s"
	>
		<h2 class="px-2.5 py-1.5 text-sm leading-6 font-semibold">Data Akun</h2>
		<dl class="divide-y divide-[#eeeeee] rounded-[5px] border border-[#eaeaea] bg-white">
			{#each data.rows as item (item.label)}
				<div class="flex min-h-12 items-center justify-between gap-4 px-4 text-sm">
					<dt class="text-neutral-500">{item.label}</dt>
					<dd class="text-right break-all">{item.value}</dd>
				</div>
			{/each}
		</dl>
	</section>

	<nav
		aria-label="Pengaturan akun"
		class="rise mt-4 divide-y divide-[#eaeaea] overflow-hidden rounded-lg border border-[#eaeaea] bg-[#f6f6f6]"
		style:animation-delay="0.12s"
	>
		<a href="{resolve('/(app)/data-kesehatan')}?from=profil" class={row}>
			<FileText size={20} />
			<span class="flex-1">Data Kesehatan Awal</span>
			<span class="flex size-[26px] items-center justify-center rounded-full bg-white">
				<ArrowRight size={14} />
			</span>
		</a>
		<a href={resolve('/lupa-sandi')} class={row}>
			<Lock size={20} />
			<span class="flex-1">Ubah Kata Sandi</span>
			<span class="flex size-[26px] items-center justify-center rounded-full bg-white">
				<ArrowRight size={14} />
			</span>
		</a>
	</nav>

	<form
		method="POST"
		action="?/logout"
		class="rise mt-4 overflow-hidden rounded-lg border border-[#eaeaea] bg-[#f6f6f6]"
		style:animation-delay="0.18s"
		use:enhance
	>
		<button type="submit" class={[row, 'cursor-pointer text-[#d40000]']}>
			<LogOut size={20} /> Keluar Akun
		</button>
	</form>
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
