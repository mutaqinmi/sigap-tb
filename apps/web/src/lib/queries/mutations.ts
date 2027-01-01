import { createMutation, useQueryClient } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';

export function useWrite<T, R>(write: (input: T) => Promise<R>, ...resources: string[]) {
	const client = useQueryClient();
	return createMutation(() => ({
		mutationFn: write,
		onSuccess: async () => {
			await Promise.all(
				resources.map((resource) => client.invalidateQueries({ queryKey: [resource] }))
			);
		}
	}));
}

export const useReadNotice = () =>
	useWrite(
		async (id: string) => {
			await api.patch('/notifications/' + id, {});
		},
		'notifications',
		'calendar',
		'dashboard',
		'patients',
		'complaints'
	);

export const useComplaintDecision = () =>
	useWrite(
		async ({ id, action }: { id: string } & Schema['ComplaintDecision']) => {
			await api.post('/complaints/' + id + '/decision', {
				action
			} satisfies Schema['ComplaintDecision']);
		},
		'complaints',
		'dashboard'
	);

export const useReceive = () =>
	useWrite(
		async (id: string) => {
			await api.post('/specimens/' + id + '/receive', {});
		},
		'specimens',
		'dashboard'
	);

export const useTaken = () =>
	useWrite(
		async (body: Schema['MedicationIntakeConfirmationCreate']) => {
			await api.post('/medication-adherence/confirmations', body);
		},
		'medication',
		'dashboard'
	);

export const useRegister = () =>
	useWrite(
		async (body: Schema['PatientCreate']) => {
			const { data } = await api.post<Schema['PatientRead']>('/patients', body);
			return data.id;
		},
		'patients',
		'dashboard'
	);
