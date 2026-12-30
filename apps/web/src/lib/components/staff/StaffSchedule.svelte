<script lang="ts">
	import { ChevronLeft, ChevronRight, Plus } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import StaffHeader from '#lib/components/staff/StaffHeader.svelte';

	type Props = {
		data: {
			header: { name: string; facility: string; hasUnread: boolean };
			date: string;
			today: string;
			requests: number;
			days: string[];
			sessions: {
				start: string;
				end: string;
				quota: number;
				filled: number;
				done: boolean;
			}[];
		};
	};

	let { data }: Props = $props();

	const format = (date: string, options: Intl.DateTimeFormatOptions) =>
		new Intl.DateTimeFormat('id-ID', { ...options, timeZone: 'UTC' }).format(new Date(date));

	const short = (date: string) => format(date, { weekday: 'short' });
	const long = (date: string) =>
		format(date, { weekday: 'long', day: 'numeric', month: 'short', year: 'numeric' });

	const link = (date: string) => `${resolve('/app/programer/jadwal')}?tanggal=${date}`;
	const add = $derived(
		data.date < data.today
			? resolve('/app/programer/jadwal/baru')
			: `${resolve('/app/programer/jadwal/baru')}?tanggal=${data.date}`
	);
</script>

<!-- Every address below comes from resolve() -->
<!-- eslint-disable svelte/no-navigation-without-resolve -->
<div class="mx-auto max-w-md md:max-w-2xl">
	<StaffHeader {...data.header} />

	<h1 class="sr-only">Jadwal Praktik</h1>

	<!-- Changing the day replaces the history entry, so "back" leaves the schedule -->
	<nav
		aria-label="Pilih tanggal"
		data-sveltekit-replacestate
		data-sveltekit-reset="false"
		class="mt-6 flex items-center gap-1.5"
	>
		<a
			href={link(data.days[0])}
			aria-label="Hari sebelumnya"
			class="flex size-11 shrink-0 items-center justify-center text-primary"
		>
			<ChevronLeft size={22} />
		</a>
		<ul class="grid min-w-0 flex-1 grid-cols-3 gap-2">
			{#each data.days as day (day)}
				<li>
					<a
						href={link(day)}
						aria-current={day === data.date ? 'date' : undefined}
						aria-label={long(day)}
						class={[
							'flex min-h-16 flex-col items-center justify-center rounded-[10px] border transition-colors active:scale-95',
							day === data.date
								? 'border-primary bg-primary text-white'
								: 'border-[#eaeaea] bg-[#f6f6f6]'
						]}
					>
						<span class="text-xs">{short(day)}</span>
						<span class="text-lg font-semibold">{format(day, { day: 'numeric' })}</span>
					</a>
				</li>
			{/each}
		</ul>
		<a
			href={link(data.days[2])}
			aria-label="Hari berikutnya"
			class="flex size-11 shrink-0 items-center justify-center text-primary"
		>
			<ChevronRight size={22} />
		</a>
	</nav>

	{#if page.url.searchParams.has('baru')}
		<p
			role="status"
			class="mt-4 rounded-field border border-primary bg-primary-soft px-3 py-2.5 text-sm text-primary"
		>
			Jadwal disimpan.
		</p>
	{/if}

	<a
		href={resolve('/app/programer/jadwal/permintaan')}
		class="mt-4 flex min-h-14 items-center gap-3 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] px-3.5 py-2 transition active:scale-[0.99]"
	>
		<span class="min-w-0 flex-1 text-sm font-semibold">Permintaan Perubahan Jadwal</span>
		{#if data.requests}
			<span
				class="shrink-0 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800"
			>
				{data.requests} menunggu
			</span>
		{/if}
		<ChevronRight size={18} class="shrink-0 text-primary" />
	</a>

	<div class="mt-5 flex items-center justify-between gap-3">
		<h2 class="min-w-0 font-semibold">Sesi {long(data.date)}</h2>
		<a
			href={add}
			class="flex h-11 shrink-0 items-center gap-1 rounded-full bg-primary px-4 text-sm font-semibold text-white transition active:scale-95"
		>
			<Plus size={16} /> Jadwal
		</a>
	</div>

	<ul class="mt-3 grid gap-3">
		{#each data.sessions as session, index (data.date + session.start)}
			<li
				class="rise flex items-center justify-between gap-3 rounded-lg border border-[#eaeaea] bg-white px-3.5 py-3"
				style:animation-delay="{index * 0.06}s"
			>
				<div class="min-w-0">
					<p class="font-semibold">{session.start} – {session.end} WIB</p>
					<p class="text-xs text-muted">
						Poli TBC · Kuota {session.filled}/{session.quota} terisi
					</p>
				</div>
				<span
					class={[
						'shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold',
						session.done ? 'bg-[#f2f2f2] text-muted' : 'bg-primary-soft text-primary'
					]}
				>
					{session.done ? 'Selesai' : 'Aktif'}
				</span>
			</li>
		{:else}
			<li
				class="rounded-lg border border-dashed border-line px-3.5 py-6 text-center text-sm text-muted"
			>
				Belum ada jadwal pada tanggal ini.
			</li>
		{/each}
	</ul>
</div>

<!-- eslint-enable svelte/no-navigation-without-resolve -->

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
