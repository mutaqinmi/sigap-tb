type State = {
	urgent: boolean;
	decision?: 'periksa' | import('./api.ts').Schema['ComplaintTriageLevel'];
};

export const isUrgent = (item: State) =>
	item.decision ? item.decision === 'darurat' : item.urgent;

export function complaintStatus(item: State) {
	if (isUrgent(item)) return { label: 'Darurat', tone: 'bg-[#fdecea] text-[#b23b1b]' };
	if (item.decision)
		return {
			label: item.decision === 'periksa' ? 'Perlu Periksa' : item.decision,
			tone: 'bg-primary-soft text-primary'
		};
	return { label: 'Perlu Divalidasi', tone: 'bg-amber-50 text-amber-800' };
}
