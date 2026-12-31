<script lang="ts">
	import { prefersReducedMotion } from 'svelte/motion';
	import { fade } from 'svelte/transition';
	import { useTaken } from '#lib/queries/mutations.ts';
	import pill from '#lib/assets/patient/pill.svg';

	type Props = {
		name: string;
		time: string;
		status: string;
		id: string;
		date: string;
		companionTime: string | null;
	};

	let { name, time, status, id, date, companionTime }: Props = $props();

	const taken = $derived(status !== 'belum_dikonfirmasi');
	const confirm = useTaken();

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);
</script>

<div class="flex items-center gap-3 px-2 pt-2">
	<img src={pill} alt="" width="20" height="20" />
	<div>
		<p class="text-sm font-semibold">{name}</p>
		<p class="text-xs text-muted">Pengingat minum obat pukul {time}</p>
	</div>
</div>

<form
	class="px-4 pt-4 pb-1"
	onsubmit={(event) => {
		event.preventDefault();
		confirm.mutate({ schedule_id: id, confirmation_date: date, status: 'diminum' });
	}}
>
	{#if confirm.isError}<p role="alert">
			Konfirmasi gagal. Periksa waktu minum dan muat ulang jadwal.
		</p>{/if}
	<button
		type="submit"
		disabled={taken || confirm.isPending}
		class={[
			'h-11 w-full cursor-pointer rounded-full text-sm font-bold disabled:cursor-default',
			taken ? 'bg-[#f3f5f4] text-[#6b838d]' : 'shake bg-[#668efb] text-white'
		]}
	>
		{#key taken}
			<span in:fade={{ duration }}>
				{status === 'diminum' ? 'Obat Sudah Diminum' : taken ? status : 'Tandai Sudah Diminum'}
			</span>
		{/key}
	</button>
	{#if companionTime}
		<p class="pt-2 text-center text-xs text-[#668efb]" in:fade={{ duration }}>
			Dikonfirmasi oleh pendamping, {companionTime}
		</p>
	{/if}
</form>

<style>
	button:not(:disabled) {
		--edge: #4368c4;
	}

	/* A short buzz that repeats a few times to draw the eye, then stops */
	@media (prefers-reduced-motion: no-preference) {
		.shake:not(:disabled) {
			animation: shake 2.4s ease-in-out 0.8s 3;
		}
	}

	@keyframes shake {
		0%,
		24%,
		100% {
			transform: translateX(0);
		}

		4%,
		12%,
		20% {
			transform: translateX(-4px);
		}

		8%,
		16% {
			transform: translateX(4px);
		}
	}
</style>
