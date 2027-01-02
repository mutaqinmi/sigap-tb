<script lang="ts">
	import { createQuery } from '@tanstack/svelte-query';
	import { api, type Schema } from '#lib/api.ts';
	import type { SessionUser } from '#lib/roles.ts';
	import { allPages, readApi } from '#lib/queries/read.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import Button from '#lib/components/Button.svelte';
	import QueryState from '#lib/components/QueryState.svelte';
	import NewPassword from '#lib/components/staff/NewPassword.svelte';

	let { user }: { user: SessionUser } = $props();
	let open = $state(false);
	let patientId = $state('');
	let username = $state('');
	let email = $state('');
	const patients = createQuery(() => ({
		queryKey: ['patients', user.id, 'unlinked'],
		enabled: open,
		queryFn: ({ signal }) =>
			allPages((q) => readApi(signal, '/api/v1/patients', q + '&unlinked=true'))
	}));
	const patient = $derived(patients.data?.find((p) => p.id === patientId));
	const issue = useWrite(
		async (body: Schema['UserCreate']) => {
			const result = await api.post<Schema['PasswordResetResponse']>('/users', body);
			return { name: body.full_name, password: result.data.temporary_password };
		},
		'users',
		'patients'
	);
	function create(event: SubmitEvent) {
		event.preventDefault();
		if (!user.cluster_id || !patient) return;
		issue.mutate({
			role: 'pasien',
			username: username.trim(),
			email: email.trim() || null,
			full_name: patient.name,
			patient_id: patient.id,
			cluster_id: user.cluster_id
		});
	}
	const box = 'block w-full rounded-field border border-line bg-white p-3';
</script>

<details bind:open class="my-3 text-sm">
	<summary class="cursor-pointer font-semibold text-primary">
		Buat akun untuk pasien terdaftar
	</summary>
	{#if patients.isError || !patients.data}<QueryState query={patients} />
	{:else if !patients.data.length}<p>Belum ada pasien tanpa akun di fasilitas ini.</p>
	{:else}
		<form class="mt-3 grid gap-3" onsubmit={create}>
			<label>
				Pasien<select required class={box} bind:value={patientId}>
					<option value="" disabled>Pilih pasien</option>
					{#each patients.data as person (person.id)}<option value={person.id}>
							{person.name} · {person.medical_record_number ?? person.code}
						</option>{/each}
				</select>
			</label>
			<label>Username<input class={box} bind:value={username} required maxlength="50" /></label>
			<label>Email<input class={box} bind:value={email} type="email" maxlength="150" /></label>
			{#if issue.isError}<p role="alert">Akun gagal dibuat. Periksa data akun Anda.</p>{/if}
			<Button disabled={issue.isPending || !user.cluster_id || !patient} type="submit">
				Buat akun
			</Button>
		</form>
	{/if}
</details>
<NewPassword
	password={issue.data?.password ?? ''}
	name={issue.data?.name ?? ''}
	ondone={() => {
		issue.reset();
		open = false;
		patientId = username = email = '';
	}}
/>
