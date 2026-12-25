<script lang="ts">
	import { tick, untrack } from 'svelte';
	import { ArrowLeft, Check, ChevronRight, Snowflake, Thermometer } from '@lucide/svelte';
	import { applyAction, deserialize } from '$app/forms';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { slide } from 'svelte/transition';
	import Button from '#lib/components/Button.svelte';
	import DateField from '#lib/components/DateField.svelte';
	import ExperienceQuestions from '#lib/components/ExperienceQuestions.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { CATEGORIES } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	const STEPS = ['Data Pasien', 'Skrining', 'Lab Sampel'];
	const QUESTIONS = [
		['diabetes', 'Riwayat diabetes melitus'],
		['hiv', 'Status HIV'],
		['smoker', 'Merokok'],
		['passive_smoker', 'Perokok pasif']
	];
	const ANSWERS = ['Ya', 'Tidak', 'Tidak Diketahui'];
	const STORAGE = [
		{ value: 'room', title: 'Suhu ruang', note: '24 jam ketahanan', icon: Thermometer },
		{
			value: 'fridge',
			title: 'Refrigerator 2 sampai 8 °C',
			note: '7 hari ketahanan',
			icon: Snowflake
		}
	];
	const box =
		'h-12 w-full rounded-field border border-line bg-white px-3.5 text-sm font-medium normal-case text-ink focus:border-primary focus:outline-none';
	const caption = 'text-xs font-semibold uppercase text-muted';
	const card =
		'flex cursor-pointer items-center gap-3 rounded-field border border-line p-3.5 text-sm has-checked:border-primary has-checked:bg-primary-soft';

	let { data }: PageProps = $props();

	let step = $state(0);
	let facility = $state('');
	let form: HTMLFormElement;
	let sheet = $state(false);
	let choice = $state('origin');
	let other = $state('');
	let category = $state('');
	let categoryOpen = $state(false);

	let experience = $state({ tb_history: '', tb_last: '', complaint: '' });
	let birthDate = $state('');
	let date = $state(untrack(() => data.today));
	let time = $state(untrack(() => data.now));
	let filled = '';
	let pending = $state(false);
	let message = $state('');

	// Uses what the patient already answered, the officer only verifies it
	function prefill() {
		const patient = form.querySelector<HTMLInputElement>('[name=patient_code]')!.value;
		const code = patient.trim().toUpperCase();
		if (code === filled) return;
		filled = code;
		experience = { tb_history: '', tb_last: '', complaint: '', ...data.screening[code] };
	}

	const categoryLabel = $derived(CATEGORIES.find((item) => item.value === category)?.label);

	async function next(event: SubmitEvent) {
		event.preventDefault();
		// A required radio inside a closed list cannot show its validation message
		if (step === 2 && !category) {
			categoryOpen = true;
			await tick();
		}
		const fields = form.querySelectorAll<HTMLInputElement>(
			`[data-step="${step}"] :is(input, select, textarea)`
		);
		if (![...fields].every((field) => field.reportValidity())) return;
		if (step === 0) prefill();
		if (step < 2) step += 1;
		else if (!facility) sheet = true;
		else {
			await register();
		}
	}

	async function register() {
		pending = true;
		const response = await fetch('?/register', {
			method: 'POST',
			body: new FormData(form),
			headers: { 'x-sveltekit-action': 'true' }
		});
		const result = deserialize(await response.text());
		const detail = result.type === 'failure' ? result.data?.message : '';
		message = typeof detail === 'string' ? detail : '';
		pending = false;
		if (result.type !== 'failure') await applyAction(result);
	}

	function choose() {
		const name = choice === 'origin' ? data.originFacility : other.trim();
		if (!name) return;
		facility = name;
		sheet = false;
	}
</script>

<svelte:head><title>Sampel baru · Sigap-TB</title></svelte:head>

{#snippet field(label: string, name: string, type = 'text', placeholder = '')}
	<label class={caption}>
		{label}
		<input {name} {type} {placeholder} required class="{box} mt-1.5" />
	</label>
{/snippet}

{#snippet radios(name: string, legend: string, options: string[])}
	<fieldset>
		<legend class={caption}>{legend}</legend>
		<div class="flex flex-wrap gap-x-5">
			{#each options as option (option)}
				<label class="flex min-h-11 items-center gap-2 text-sm">
					<input type="radio" {name} value={option} required class="size-4 accent-primary" />
					{option}
				</label>
			{/each}
		</div>
	</fieldset>
{/snippet}

<div class="mx-auto max-w-md">
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/(app)/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-lg font-bold">Sampel baru</h1>
	</header>

	<ol class="mt-4 grid grid-cols-3 text-center text-xs">
		{#each STEPS as label, index (label)}
			<li class="relative" aria-current={index === step ? 'step' : undefined}>
				{#if index > 0}
					<span
						class="absolute top-4 right-[calc(50%+1.25rem)] left-[calc(-50%+1.25rem)] h-px bg-line"
					>
						<span
							class={[
								'block h-full origin-left bg-primary transition-transform duration-500',
								index > step && 'scale-x-0'
							]}
						></span>
					</span>
				{/if}
				<span
					class={[
						'mx-auto mb-1 flex size-8 items-center justify-center rounded-full border transition-colors duration-300',
						index < step && 'border-primary bg-primary text-white',
						index === step && 'border-primary text-primary ring-2 ring-primary/20',
						index > step && 'border-line text-muted'
					]}
				>
					{#if index < step}<Check size={16} />{:else}0{index + 1}{/if}
				</span>
				<span class={index <= step ? 'text-primary' : 'text-muted'}>{label}</span>
			</li>
		{/each}
	</ol>

	<form bind:this={form} onsubmit={next} novalidate class="mt-5">
		<div class="rounded-field border border-line bg-surface p-1">
			<h2 class="px-2 py-2 text-sm font-bold">
				Input {['Data Pasien', 'Skrining Pasien', 'Lab Sampel'][step]}
			</h2>
			<div class="rounded-field border border-line bg-white p-3">
				<div data-step="0" hidden={step !== 0} class="step grid gap-4">
					{@render field('ID Pasien', 'patient_code')}
					{@render field('Nama Pasien', 'name')}
					{@render radios('sex', 'Jenis Kelamin', ['Laki-laki', 'Perempuan'])}
					<DateField
						label="Tanggal Lahir"
						name="birth_date"
						type="date"
						max={data.today}
						placeholder="DD / MM / YYYY"
						bind:value={birthDate}
					/>
					{@render field('No HP', 'phone', 'tel', '+62')}
				</div>

				<div data-step="1" hidden={step !== 1} class="step grid gap-4">
					{#each QUESTIONS as [name, legend] (name)}
						{@render radios(name, legend, ANSWERS)}
					{/each}
				</div>

				<div data-step="2" hidden={step !== 2} class="step grid gap-4">
					<input type="hidden" name="facility" value={facility} />
					<fieldset>
						<legend class="{caption} mb-1.5">Metode Uji</legend>
						<div class="grid grid-cols-2 gap-2">
							{#each ['TCM', 'Mikroskopis'] as method (method)}
								<label class="{card} uppercase">
									<input
										type="radio"
										name="method"
										value={method}
										required
										class="size-4 accent-primary"
									/>
									{method}
								</label>
							{/each}
						</div>
					</fieldset>
					<fieldset>
						<legend class="{caption} mb-1.5">Kategori Sampel</legend>
						<button
							type="button"
							aria-expanded={categoryOpen}
							onclick={() => (categoryOpen = !categoryOpen)}
							class="{box} flex items-center justify-between text-left"
						>
							{categoryLabel ?? 'Pilih kategori sampel'}
							<ChevronRight
								size={18}
								class={['transition-transform', categoryOpen && 'rotate-90']}
							/>
						</button>
						<div hidden={!categoryOpen} class="step mt-1 rounded-field border border-line p-1">
							{#each CATEGORIES as item (item.value)}
								<label
									class="flex min-h-11 items-center justify-between rounded-field px-3 text-sm has-checked:bg-surface"
								>
									{item.label}
									<input
										type="radio"
										name="category"
										value={item.value}
										required
										bind:group={category}
										onclick={() => (categoryOpen = false)}
										class="size-4 accent-primary"
									/>
								</label>
							{/each}
						</div>
					</fieldset>
					<DateField
						label="Tanggal Pengambilan Sampel"
						name="date"
						type="date"
						max={data.today}
						placeholder="Pilih tanggal"
						bind:value={date}
					/>
					<DateField
						label="Waktu Pengambilan Sampel"
						name="time"
						type="time"
						placeholder="Pilih waktu"
						bind:value={time}
					/>
					<fieldset class="grid gap-2">
						<legend class="{caption} mb-1.5">Disimpan di</legend>
						{#each STORAGE as item (item.value)}
							<label class="{card} group">
								<input
									type="radio"
									name="storage"
									value={item.value}
									checked={item.value === 'room'}
									class="sr-only"
								/>
								<item.icon size={22} class="text-primary" />
								<span class="flex-1">
									<span class="block font-semibold">{item.title}</span>
									<span class="text-muted">{item.note}</span>
								</span>
								<Check size={18} class="invisible text-primary group-has-checked:visible" />
							</label>
						{/each}
					</fieldset>
					<label class={caption}>
						Faskes Asal
						<input
							value={data.originFacility}
							readonly
							class="{box} mt-1.5 bg-surface! text-muted!"
						/>
					</label>
					<div>
						<p class="{caption} mb-1.5">Faskes Pemeriksa</p>
						<button
							type="button"
							onclick={() => (sheet = true)}
							class="{box} flex items-center justify-between text-left"
						>
							{facility || 'Pilih faskes pemeriksa'}
							<ChevronRight size={18} />
						</button>
					</div>
					<label class={caption}>
						Catatan (opsional)
						<textarea
							name="notes"
							rows="3"
							placeholder="Berikan catatan tambahan di sini"
							class="{box} mt-1.5 h-24 py-3"></textarea>
					</label>
				</div>
			</div>
		</div>

		<div
			data-step="1"
			hidden={step !== 1}
			class="step mt-5 rounded-field border border-line bg-surface p-1"
		>
			<h2 class="px-2 py-2 text-sm font-bold">Isi Sesuai Pengalaman Anda</h2>
			<div class="grid gap-4 rounded-field border border-line bg-white p-3">
				<ExperienceQuestions bind:answers={experience} />
			</div>
		</div>

		{#if message}
			<p role="alert" transition:slide class="pt-3 text-sm text-red-700">{message}</p>
		{/if}

		<div class="mt-6 flex gap-3">
			<Button
				type="button"
				variant="outline"
				class="w-20! border-2"
				onclick={() => (step ? (step -= 1) : goto(resolve('/(app)/sampel')))}
			>
				<ArrowLeft size={18} /><span class="sr-only">Sebelumnya</span>
			</Button>
			<Button type="submit" disabled={pending}>{step < 2 ? 'Selanjutnya' : 'Buat QR Code'}</Button>
		</div>
	</form>
</div>

<Sheet bind:open={sheet} label="Pilih Faskes Pemeriksa">
	<h2 class="font-bold text-primary">Pilih Faskes Pemeriksa</h2>
	<div class="mt-3 grid gap-2">
		<label class={card}>
			<input type="radio" value="origin" bind:group={choice} class="size-4 accent-primary" />
			<span>
				<span class="block font-semibold">Sama dengan faskes asal</span>
				<span class="text-muted">{data.originFacility}</span>
			</span>
		</label>
		<label class="{card} font-semibold">
			<input type="radio" value="other" bind:group={choice} class="size-4 accent-primary" />
			Faskes lain
		</label>
	</div>
	{#if choice === 'other'}
		<label transition:slide class="mt-4 block text-sm font-semibold">
			Daftar faskes
			<input bind:value={other} placeholder="Ketik nama faskes" class="{box} mt-1.5" />
		</label>
	{/if}
	<Button class="mt-4" onclick={choose}>Pilih</Button>
	<button
		type="button"
		onclick={() => (sheet = false)}
		class="mt-2 h-11 w-full font-semibold text-primary"
	>
		Batal
	</button>
</Sheet>

<style>
	/* Replays every time a hidden step or list is shown again */
	.step {
		animation: step-in 0.25s ease-out;
	}

	@keyframes step-in {
		from {
			opacity: 0;
			transform: translateX(12px);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.step {
			animation: none;
		}
	}
</style>
