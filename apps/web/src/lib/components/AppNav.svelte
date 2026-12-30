<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import type { NavItem } from '#lib/navigation.ts';

	let { items }: { items: NavItem[] } = $props();

	const isActive = (slug: string) => page.url.pathname === `/app/${slug}`;
</script>

<!-- One nav element: bottom bar below the lg breakpoint, sidebar from lg up -->
<nav
	aria-label="Menu utama"
	class="fixed inset-x-0 bottom-0 z-10 rounded-t-card border-t border-line bg-white pb-[env(safe-area-inset-bottom)] shadow-nav lg:inset-y-0 lg:right-auto lg:w-64 lg:rounded-none lg:border-t-0 lg:border-r lg:p-4 lg:shadow-none"
>
	<p class="hidden px-3 pt-2 pb-6 text-lg font-bold lg:block">Sigap-TB</p>

	<ul class="flex lg:flex-col lg:gap-1">
		{#each items as item (item.slug)}
			{@const active = isActive(item.slug)}
			<li class="flex-1 lg:flex-none">
				<!-- eslint-disable svelte/no-navigation-without-resolve -- the role-prefixed slug extends the resolved app base -->
				<a
					href={`${resolve('/app')}/${item.slug}`}
					aria-current={active ? 'page' : undefined}
					class={[
						'group flex h-18 flex-col items-center justify-center gap-1 text-[11px]',
						'lg:h-12 lg:flex-row lg:justify-start lg:gap-3 lg:rounded-field lg:px-3 lg:text-sm',
						active ? 'font-bold text-primary lg:bg-primary-soft' : 'font-medium text-muted',
						!active && 'lg:hover:bg-surface'
					]}
				>
					<span
						class={[
							'flex items-center justify-center rounded-full lg:m-0 lg:size-6 lg:bg-transparent lg:text-current lg:shadow-none',
							item.featured
								? '-mt-8 size-14 bg-primary text-white shadow-lg'
								: ['h-8 w-12', active && 'bg-primary-soft']
						]}
					>
						<item.icon size={22} />
					</span>
					{item.label}
				</a>
				<!-- eslint-enable svelte/no-navigation-without-resolve -->
			</li>
		{/each}
	</ul>
</nav>
