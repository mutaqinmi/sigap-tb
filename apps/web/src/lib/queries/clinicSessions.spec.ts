import { expect, it } from 'vitest';
import { clinicDay } from './clinicSessions.ts';

it('uses the Jakarta calendar day, including the UTC month boundary', () => {
	const row = {
		id: 'session',
		cluster_id: 'facility',
		version: 1,
		status: 'open',
		quota: 6,
		reserved: 3,
		starts_at: '2027-01-31T17:30:00Z',
		ends_at: '2027-01-31T18:30:00Z'
	};
	const view = clinicDay([row], '2027-02-01');
	expect(view.days).toEqual(['2027-01-31', '2027-02-01', '2027-02-02']);
	expect(view.sessions).toMatchObject([{ start: '00:30', end: '01:30', filled: 3, quota: 6 }]);
	expect(clinicDay([row], '2027-01-31').sessions).toEqual([]);
});
