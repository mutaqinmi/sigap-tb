<script lang="ts">
	import { ArrowRight } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	let { companion }: { companion: boolean } = $props();
	import illustration from '#lib/assets/patient/health-banner.png';
</script>

<section
	class="relative h-34 overflow-hidden rounded-lg bg-linear-to-b from-[#f2f8fc] to-[#aacdee] to-180% p-4 shadow-[2px_2px_8px_rgb(0_0_0/0.16)]"
>
	<div class="pointer-events-none absolute top-2.5 -right-2 h-29 w-33 overflow-hidden">
		<img src={illustration} alt="" class="absolute top-[-21%] left-0 h-[143%] w-full max-w-none" />
	</div>

	<div class="relative max-w-48">
		<h2 class="text-sm font-semibold text-[#245c75]">Data Kesehatan Awal</h2>
		<p class="mt-1.5 text-[11px] font-medium text-[#4c849c]">
			Bantu petugas mengenali riwayat dan keluhan {companion ? 'pasien' : 'Anda'}.
		</p>
	</div>
	<a
		href={resolve('/app/pasien/profil/data-kesehatan')}
		class="absolute bottom-4 left-4 flex items-center gap-2 rounded-full bg-white px-3 py-2 text-[11px] font-semibold text-primary transition active:scale-95"
	>
		{companion ? 'Isi Data Pasien' : 'Isi Data Kesehatan'}
		<ArrowRight size={14} />
	</a>
</section>
