<script lang="ts">
	import PatientProfile from '#lib/components/patient/PatientProfile.svelte';
	import { AtSign, Hospital, IdCard, LogOut, Mail } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import { ROLE_LABELS } from '#lib/roles.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const name = $derived(data.profile.fullName ?? data.user.name);
	const initials = $derived(
		name
			.split(' ')
			.map((word) => word[0])
			.slice(0, 2)
			.join('')
	);

	const rows = $derived(
		[
			{ label: 'ID', value: data.profile.id, icon: IdCard },
			{ label: 'Username', value: data.user.username, icon: AtSign },
			{ label: 'Email', value: data.profile.email, icon: Mail },
			{ label: 'Faskes', value: data.profile.facility, icon: Hospital }
		].filter((row) => row.value)
	);
</script>

<svelte:head><title>Profil · Sigap-TB</title></svelte:head>

{#if data.patient}
	<PatientProfile data={data.patient} />
{:else}
	<div class="mx-auto max-w-md md:max-w-2xl">
		<h1 class="flex h-11 items-center justify-center text-xl font-semibold">Profil</h1>

		<div class="profile mt-4 grid items-start gap-4 md:grid-cols-[2fr_3fr]">
			<Card class="flex flex-col items-center py-6! text-center">
				<span
					class="flex size-24 items-center justify-center rounded-full bg-primary-soft text-3xl font-bold text-primary"
					aria-hidden="true"
				>
					{initials}
				</span>
				<p class="mt-3 text-lg font-bold">{name}</p>
				<p
					class="mt-1 rounded-full border border-primary/40 px-3 py-0.5 text-xs font-semibold text-primary"
				>
					{ROLE_LABELS[data.user.role]}
				</p>
			</Card>

			<Card>
				<h2 class="text-sm font-semibold">Informasi Akun</h2>
				<dl class="mt-2 divide-y divide-line/50">
					{#each rows as row (row.label)}
						<div class="flex items-center gap-3 py-3">
							<span class="text-primary" aria-hidden="true"><row.icon size={20} /></span>
							<div class="min-w-0">
								<dt class="text-xs font-semibold text-muted uppercase">{row.label}</dt>
								<dd class="text-sm break-all">{row.value}</dd>
							</div>
						</div>
					{/each}
				</dl>
			</Card>
		</div>

		<form method="POST" action="?/logout" class="mt-6" use:enhance>
			<Button type="submit" variant="outline"><LogOut size={18} /> Keluar</Button>
		</form>
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.profile > :global(*) {
			animation: rise 0.35s ease-out backwards;
		}

		.profile > :global(:nth-child(2)) {
			animation-delay: 0.08s;
		}
	}
</style>
