<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { useCreateSession, SessionOverlap } from '#lib/queries/clinicSessions.ts';
	import { superForm, defaults, setError } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import DateField from '#lib/components/DateField.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { QUOTAS, scheduleSchema, todayJakarta } from '#lib/schemas/schedule.ts';
	import type { PageProps } from './$types';

	const quotas = QUOTAS.map((value) => ({ value, label: value }));

	let { data }: PageProps = $props();

	let restored = $state(false);
	let sent = false;

	const create = useCreateSession();
	const complaint = untrack(() => page.url.searchParams.get('keluhan'));
	const back =
		complaint && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(complaint)
			? resolve('/app/programer/keluhan/[id]', { id: complaint })
			: undefined;
	const requested = untrack(() => page.url.searchParams.get('tanggal') ?? '');
	const date =
		/^\d{4}-\d{2}-\d{2}$/.test(requested) && requested >= todayJakarta() ? requested : '';
	const initial = { date, start: '', end: '', quota: '6' };
	const draftKey = untrack(() => data.user.username + ':schedule');
	const { form, errors, submitting, enhance } = superForm(
		defaults({ ...initial }, zod4Client(scheduleSchema)),
		{
			SPA: true,
			validators: zod4Client(scheduleSchema),
			resetForm: false,
			async onUpdate({ form }) {
				if (!form.valid) return;
				try {
					await create.mutateAsync({ user: data.user, form: form.data });
				} catch (e) {
					setError(
						form,
						'start',
						e instanceof SessionOverlap
							? 'Bentrok dengan sesi lain di tanggal ini.'
							: 'Gagal menyimpan jadwal. Periksa data dan coba lagi.'
					);
					return;
				}
				sent = true;
				dropDraft(draftKey);
				if (back) {
					// eslint-disable-next-line svelte/no-navigation-without-resolve -- validated complaint route resolved above
					await goto(back);
					return;
				}
				// eslint-disable-next-line svelte/no-navigation-without-resolve -- Only the query string follows the resolved route.
				await goto(`${resolve('/app/programer/jadwal')}?tanggal=${form.data.date}&baru=1`);
			}
		}
	);
	const dirty = () =>
		Object.entries($form).some(([name, value]) => value !== initial[name as keyof typeof initial]);

	onMount(() => {
		const draft = readDraft<typeof $form>(draftKey);
		if (!draft) return;
		$form = { ...draft };
		restored = true;
	});

	function clear() {
		dropDraft(draftKey);
		$form = { ...initial };
		$errors = {};
		restored = false;
	}
</script>

<svelte:head><title>Tambah Jadwal Poli · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl">
	<PageHeader title="Tambah Jadwal Poli" back={back ?? resolve('/app/programer/jadwal')} />

	{#if restored}
		<DraftNotice onremove={clear} />
	{/if}

	<form method="POST" novalidate use:enhance class="mt-4 flex flex-1 flex-col">
		<div class="pb-6">
			<Panel title="Input Jadwal Poli TBC">
				<div class="grid gap-4 p-0.5">
					<DateField
						label="Tanggal Praktik"
						name="date"
						type="date"
						placeholder="DD / MM / YYYY"
						error={$errors.date}
						bind:value={$form.date}
					/>
					<div class="grid grid-cols-2 items-start gap-3">
						<DateField
							label="Jam Mulai"
							name="start"
							type="time"
							placeholder="00 : 00"
							error={$errors.start}
							bind:value={$form.start}
						/>
						<DateField
							label="Jam Selesai"
							name="end"
							type="time"
							placeholder="00 : 00"
							error={$errors.end}
							bind:value={$form.end}
						/>
					</div>
					<FieldSelect
						label="Kuota Pasien"
						name="quota"
						options={quotas}
						error={$errors.quota}
						bind:value={$form.quota}
					/>
				</div>
			</Panel>
		</div>

		<BottomBar>
			<Button type="submit" disabled={$submitting}>Simpan</Button>
		</BottomBar>
	</form>
</div>

<LeaveGuard
	active={() => !sent && dirty()}
	onsave={() => saveDraft(draftKey, { ...$form })}
	ondiscard={() => dropDraft(draftKey)}
/>
