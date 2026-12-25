<script lang="ts">
	import { ArrowLeft, Camera } from '@lucide/svelte';
	import { onMount, tick } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import { parseSpecimenQr } from '#lib/qr.ts';

	let video: HTMLVideoElement;
	let photoInput: HTMLInputElement;
	let sender: HTMLFormElement;
	let scanner: import('qr-scanner').default | undefined;

	let patient = $state('');
	let category = $state('');
	let live = $state(false);
	let busy = false;
	let message = $state('');

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);

	onMount(() => {
		let closed = false;

		const start = async () => {
			const { default: QrScanner } = await import('qr-scanner');
			if (closed) return;
			scanner = new QrScanner(video, (result) => void handle(result.data), {
				preferredCamera: 'environment',
				returnDetailedScanResult: true
			});
			try {
				await scanner.start();
				live = true;
			} catch {
				message = 'Kamera tidak bisa dibuka. Tekan tombol kamera untuk memotret QR.';
			}
			// The page may have been left while the camera was still starting
			if (closed) scanner.destroy();
		};
		void start();

		return () => {
			closed = true;
			scanner?.destroy();
		};
	});

	async function handle(text: string) {
		if (busy) return;
		const found = parseSpecimenQr(text);
		if (!found) {
			message = 'QR ini bukan QR sampel Sigap-TB.';
			return;
		}
		busy = true;
		message = '';
		patient = found.patientCode;
		category = found.category;
		await tick();
		sender.requestSubmit();
	}

	async function readPhoto() {
		const file = photoInput.files?.[0];
		if (!file) return;
		try {
			const { default: QrScanner } = await import('qr-scanner');
			const result = await QrScanner.scanImage(file, { returnDetailedScanResult: true });
			await handle(result.data);
		} catch {
			message = 'QR tidak terbaca. Coba foto ulang lebih dekat.';
		}
		photoInput.value = '';
	}
</script>

<svelte:head><title>Pindai QR Spesimen · Sigap-TB</title></svelte:head>

<div class="-mx-5 -my-6 flex h-dvh flex-col md:mx-auto md:max-w-md lg:my-0 lg:h-[80dvh]">
	<header class="relative flex h-18 shrink-0 items-center justify-center">
		<a
			href={resolve('/(app)/[section]', { section: 'beranda' })}
			aria-label="Kembali"
			class="absolute left-5 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Pindai QR Spesimen</h1>
	</header>

	<div class="relative min-h-0 flex-1 overflow-hidden bg-black lg:rounded-field">
		<video bind:this={video} class="size-full object-cover" playsinline muted></video>

		<div
			class="pointer-events-none absolute top-[42%] left-1/2 size-44 -translate-x-1/2 -translate-y-1/2"
			aria-hidden="true"
		>
			{#each ['top-0 left-0 border-t-4 border-l-4 rounded-tl-3xl', 'top-0 right-0 border-t-4 border-r-4 rounded-tr-3xl', 'bottom-0 left-0 border-b-4 border-l-4 rounded-bl-3xl', 'bottom-0 right-0 border-b-4 border-r-4 rounded-br-3xl'] as corner (corner)}
				<span class={['absolute size-12 border-primary', corner]}></span>
			{/each}
			{#if live}<span class="scan-line absolute inset-x-3 h-0.5 bg-primary"></span>{/if}
		</div>

		{#if message}
			<p
				role="alert"
				transition:slide={{ duration }}
				class="absolute inset-x-5 top-5 rounded-field bg-white p-3 text-sm text-red-700"
			>
				{message}
			</p>
		{/if}

		<button
			type="button"
			aria-label="Foto QR"
			onclick={() => photoInput.click()}
			class="absolute bottom-10 left-1/2 flex size-15 -translate-x-1/2 cursor-pointer items-center justify-center rounded-full border-2 border-white text-white transition active:scale-90"
		>
			<Camera size={22} />
		</button>
		<input
			bind:this={photoInput}
			type="file"
			accept="image/*"
			capture="environment"
			class="hidden"
			onchange={readPhoto}
		/>
	</div>
</div>

<form
	bind:this={sender}
	method="POST"
	use:enhance={() =>
		async ({ result, update }) => {
			if (result.type === 'redirect') return update();
			message = 'Sampel tidak ditemukan.';
			// Waits a moment so the same QR is not sent again right away
			setTimeout(() => (busy = false), 2000);
		}}
>
	<input type="hidden" name="patient" value={patient} />
	<input type="hidden" name="category" value={category} />
</form>

<style>
	.scan-line {
		top: 50%;
	}

	@media (prefers-reduced-motion: no-preference) {
		.scan-line {
			animation: sweep 2s ease-in-out infinite alternate;
		}
	}

	@keyframes sweep {
		from {
			top: 10%;
		}
		to {
			top: 90%;
		}
	}
</style>
