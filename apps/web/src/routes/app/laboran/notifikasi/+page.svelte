<script lang="ts">
	import { ArrowLeft, Bell } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { scale } from 'svelte/transition';
	import { useReadNotice } from '#lib/queries/mutations.ts';
	const mark = useReadNotice();
	import { afterNavigate } from '$app/navigation';
	import { resolve } from '$app/paths';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { inbox } from '#lib/queries/notifications.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => ({
		queryKey: ['notifications', route.user.id],
		queryFn: ({ signal }) => inbox(signal)
	}));
	const data = $derived(query.data!);

	// Go back to the screen the bell was tapped on
	const origins: Record<string, string> = {
		'/app/laboran/sampel': resolve('/app/laboran/sampel'),
		'/app/laboran/riwayat': resolve('/app/laboran/riwayat')
	};
	let back = $state(resolve('/app/laboran') as string);
	afterNavigate(({ from }) => {
		const origin = origins[from?.url.pathname ?? ''];
		if (origin) back = origin;
	});

	const duration = $derived(prefersReducedMotion.current ? 0 : 200);
</script>

<svelte:head><title>Notifikasi · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md">
		<header class="grid grid-cols-[44px_1fr_44px] items-center pb-5">
			<!-- eslint-disable svelte/no-navigation-without-resolve -- built with resolve() above -->
			<a
				href={back}
				aria-label="Kembali"
				class="flex size-11 items-center justify-center rounded-full text-primary transition active:scale-90"
			>
				<ArrowLeft size={24} />
			</a>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
			<h1 class="text-center text-xl font-semibold">Notifikasi</h1>
		</header>

		{#if mark.isError}<p role="alert">
				Notifikasi gagal diperbarui.
			</p>{/if}{#each data.groups as group, index (group.label)}
			<section class="rise" style:animation-delay="{index * 0.06}s">
				<h2 class="pt-4 pb-1 text-xs font-medium text-neutral-500">{group.label}</h2>
				<ul>
					{#each group.items as item (item.id)}
						<li class="border-b border-[#eeeeee]">
							<form
								onsubmit={(event) => {
									event.preventDefault();
									mark.mutate(item.id);
								}}
							>
								<!-- Only an unread item has something to do when tapped -->
								<button
									type="submit"
									disabled={!item.unread || mark.isPending}
									class="flex w-full items-start gap-4 py-4 text-left transition-colors enabled:cursor-pointer enabled:active:bg-[#f6f6f6]"
								>
									<span
										class={[
											'flex size-[42px] shrink-0 items-center justify-center rounded-full',
											item.kind === 'obat' || item.kind === 'keluhan'
												? 'bg-[#fff3e3] text-[#f0b04a]'
												: 'bg-[#e6f4f7] text-primary'
										]}
									>
										<Bell size={20} />
									</span>
									<span class="min-w-0 flex-1">
										<span class="block text-sm leading-[18px] font-semibold">{item.title}</span>
										<span class="block pt-0.5 text-xs text-neutral-500">{item.date}</span>
									</span>
									<span class="flex shrink-0 flex-col items-end gap-2 text-xs text-neutral-500">
										{item.time}
										{#if item.unread}
											<span class="size-[7px] rounded-full bg-primary" out:scale={{ duration }}>
												<span class="sr-only">Belum dibaca</span>
											</span>
										{/if}
									</span>
								</button>
							</form>
						</li>
					{/each}
				</ul>
			</section>
		{/each}
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
